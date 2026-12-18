"""Tests for initial preview login seeding."""

from io import StringIO
from pathlib import Path
from unittest import TestCase

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from api.auth import get_settings
from api.config import Settings
from api.db import Account, AccountPassword, Base
from api.main import app
from api.security import verify_preview_password
from api.seed_demo_access import run_seed, seed_initial_login

assertions = TestCase()
ORIGINAL_CREDENTIAL = "original-credential"
CHANGED_CREDENTIAL = "changed-credential"
PREVIEW_CREDENTIAL = "preview-credential"


async def _create_schema(database_url: str) -> None:
    """Create test tables in an explicitly configured database."""

    engine = create_async_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
    finally:
        await engine.dispose()


async def _load_seeded_password_hash(database_url: str) -> str:
    """Load the single seeded password hash from a test database."""

    engine = create_async_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with session_factory() as session:
            result = await session.execute(
                select(Account, AccountPassword)
                .join(
                    AccountPassword,
                    AccountPassword.account_id == Account.id,
                )
                .where(Account.normalized_email == "admin@example.com"),
            )
            account, account_password = result.one()
            assertions.assertEqual(account.role, "manager")
            return account_password.password_hash
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_local_sqlite_seed_supports_initial_login_and_rerun(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify local fallback seeding and sign-in.

    run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-003
    AC-003 verifies a fresh local SQLite database is seeded when
    DATABASE_URL is absent. AC-005 verifies the original seeded
    credentials can sign in after a normal rerun.
    """

    local_database = Path(__file__).resolve().parents[1] / "pulsefit.db"
    if local_database.exists():
        local_database.unlink()

    monkeypatch.delenv("DATABASE_URL", raising=False)
    settings = Settings(
        APP_ENV="preview",
        SEED_INITIAL_LOGIN=True,
        SEED_ADMIN_EMAIL="Admin@Example.com",
        SEED_ADMIN_PASSWORD=ORIGINAL_CREDENTIAL,
        SEED_ADMIN_ROLE="manager",
        SESSION_COOKIE_SECURE=False,
    )
    changed_settings = Settings(
        APP_ENV="preview",
        SEED_INITIAL_LOGIN=True,
        SEED_ADMIN_EMAIL="admin@example.com",
        SEED_ADMIN_PASSWORD=CHANGED_CREDENTIAL,
        SEED_ADMIN_ROLE="manager",
        SESSION_COOKIE_SECURE=False,
    )

    try:
        assertions.assertEqual(
            await seed_initial_login(settings),
            "Initial login account created.",
        )
        assertions.assertTrue(local_database.exists())
        assertions.assertEqual(
            await seed_initial_login(changed_settings),
            "Initial login account already exists.",
        )

        app.dependency_overrides[get_settings] = lambda: settings
        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "admin@example.com",
                    "password": ORIGINAL_CREDENTIAL,
                },
            )

        assertions.assertEqual(response.status_code, 200)
        assertions.assertEqual(
            response.json()["defaultRoute"],
            "/management/reports",
        )
    finally:
        app.dependency_overrides.clear()
        if local_database.exists():
            local_database.unlink()


@pytest.mark.asyncio
async def test_configured_database_rerun_and_force_reset(
    tmp_path: Path,
) -> None:
    """Verify configured database seed idempotency and forced rotation.

    run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-003
    AC-003 verifies the configured database is seeded when DATABASE_URL is
    set. AC-004 verifies reruns do not duplicate or rotate by default, and
    SEED_ADMIN_FORCE_RESET rotates the existing account password.
    """

    database_url = f"sqlite+aiosqlite:///{tmp_path / 'configured.db'}"
    await _create_schema(database_url)

    first_settings = Settings(
        APP_ENV="preview",
        DATABASE_URL=database_url,
        SEED_INITIAL_LOGIN=True,
        SEED_ADMIN_EMAIL="admin@example.com",
        SEED_ADMIN_PASSWORD=ORIGINAL_CREDENTIAL,
        SEED_ADMIN_ROLE="manager",
    )
    changed_settings = Settings(
        APP_ENV="preview",
        DATABASE_URL=database_url,
        SEED_INITIAL_LOGIN=True,
        SEED_ADMIN_EMAIL="ADMIN@example.com",
        SEED_ADMIN_PASSWORD=CHANGED_CREDENTIAL,
        SEED_ADMIN_ROLE="desk",
    )
    force_settings = Settings(
        APP_ENV="preview",
        DATABASE_URL=database_url,
        SEED_INITIAL_LOGIN=True,
        SEED_ADMIN_EMAIL="admin@example.com",
        SEED_ADMIN_PASSWORD=CHANGED_CREDENTIAL,
        SEED_ADMIN_ROLE="desk",
        SEED_ADMIN_FORCE_RESET=True,
    )

    assertions.assertEqual(
        await seed_initial_login(first_settings),
        "Initial login account created.",
    )
    original_hash = await _load_seeded_password_hash(database_url)
    assertions.assertEqual(
        await seed_initial_login(changed_settings),
        "Initial login account already exists.",
    )
    rerun_hash = await _load_seeded_password_hash(database_url)
    assertions.assertEqual(rerun_hash, original_hash)
    assertions.assertTrue(
        verify_preview_password(ORIGINAL_CREDENTIAL, rerun_hash),
    )
    assertions.assertFalse(
        verify_preview_password(CHANGED_CREDENTIAL, rerun_hash),
    )

    assertions.assertEqual(
        await seed_initial_login(force_settings),
        "Initial login account password rotated.",
    )
    rotated_hash = await _load_seeded_password_hash(database_url)
    assertions.assertNotEqual(rotated_hash, original_hash)
    assertions.assertTrue(
        verify_preview_password(CHANGED_CREDENTIAL, rotated_hash),
    )


@pytest.mark.asyncio
async def test_seed_command_reports_configured_database_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Verify supplied broken database URLs fail without fallback.

    run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-003
    AC-005 verifies database or migration failure exits nonzero with a
    useful sanitized error instead of falling back to local SQLite.
    """

    database_url = f"sqlite+aiosqlite:///{tmp_path / 'missing-schema.db'}"
    monkeypatch.setenv("APP_ENV", "preview")
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("SEED_INITIAL_LOGIN", "true")
    monkeypatch.setenv("SEED_ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", "do-not-print")
    monkeypatch.setenv("SEED_ADMIN_ROLE", "manager")
    stderr = StringIO()

    exit_code = await run_seed(stderr=stderr)

    assertions.assertEqual(exit_code, 1)
    error_output = stderr.getvalue()
    assertions.assertIn(
        "database, migration, or permission error",
        error_output,
    )
    assertions.assertNotIn("do-not-print", error_output)
    assertions.assertIn(str(tmp_path / "missing-schema.db"), error_output)


@pytest.mark.asyncio
async def test_initial_login_route_discloses_when_preview_enabled() -> None:
    """Verify guarded initial credential disclosure.

    run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-003
    AC-006 verifies configured initial credentials are returned only when
    SHOW_LOGIN_CREDENTIALS is true in a non-production preview mode.
    """

    hidden_settings = Settings(
        APP_ENV="preview",
        SHOW_LOGIN_CREDENTIALS=False,
        SEED_ADMIN_EMAIL="admin@example.com",
        SEED_ADMIN_PASSWORD=PREVIEW_CREDENTIAL,
        SEED_ADMIN_ROLE="manager",
    )
    shown_settings = Settings(
        APP_ENV="preview",
        SHOW_LOGIN_CREDENTIALS=True,
        SEED_ADMIN_EMAIL="admin@example.com",
        SEED_ADMIN_PASSWORD=PREVIEW_CREDENTIAL,
        SEED_ADMIN_ROLE="manager",
    )
    transport = ASGITransport(app=app)

    try:
        app.dependency_overrides[get_settings] = lambda: hidden_settings
        async with AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            hidden_response = await client.get("/api/v1/auth/initial-login")
        assertions.assertEqual(hidden_response.status_code, 404)

        app.dependency_overrides[get_settings] = lambda: shown_settings
        async with AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            shown_response = await client.get("/api/v1/auth/initial-login")

        assertions.assertEqual(shown_response.status_code, 200)
        assertions.assertEqual(
            shown_response.headers["cache-control"],
            "no-store",
        )
        assertions.assertEqual(
            shown_response.json(),
            {
                "email": "admin@example.com",
                "role": "manager",
                "password": PREVIEW_CREDENTIAL,
            },
        )
    finally:
        app.dependency_overrides.clear()
