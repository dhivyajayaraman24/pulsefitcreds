"""Integration tests for preview auth and managed sign-in boundaries."""

import json
from datetime import timedelta
from pathlib import Path
from unittest import TestCase
from urllib.parse import parse_qs, urlparse

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from api.auth import get_settings
from api.config import Settings
from api.db import (
    Account,
    AccountBranchGrant,
    Base,
    Branch,
    get_db,
    now_utc,
)
from api.identity import (
    IdentityProviderError,
    OidcHttpAdapter,
    VerifiedIdentity,
    set_identity_adapter,
)
from api.main import app
from api.seed_demo_access import seed_initial_login

assertions = TestCase()
PROVIDER_BASE_URL = "https://identity.example.test"
OIDC_CLIENT_VALUE = "ephemeral-client-secret"
PREVIEW_LOGIN_VALUE = "ephemeral-preview-password"
ROTATED_LOGIN_VALUE = "different-runtime-password"
PRODUCTION_SESSION_VALUE = "production-session-secret"
PRODUCTION_LOGIN_VALUE = "runtime-only-password"


class ManagedIdentityAdapter:
    """Test adapter that returns configured managed identity claims."""

    def __init__(
        self,
        *,
        subject: str = "manager-subject",
        amr: tuple[str, ...] = ("mfa",),
        acr: str | None = None,
        auth_age_seconds: int = 0,
    ) -> None:
        self.subject = subject
        self.amr = amr
        self.acr = acr
        self.auth_age_seconds = auth_age_seconds

    async def exchange_code(
        self,
        *,
        code: str,
        redirect_uri: str,
        code_verifier: str,
        nonce: str,
        settings: Settings,
    ) -> VerifiedIdentity:
        """Return local test claims without a provider fetch."""

        _ = (code, redirect_uri, code_verifier, settings)
        return VerifiedIdentity(
            issuer=PROVIDER_BASE_URL,
            subject=self.subject,
            auth_time=int(
                (now_utc() - timedelta(seconds=self.auth_age_seconds))
                .timestamp(),
            ),
            nonce=nonce,
            amr=self.amr,
            acr=self.acr,
        )


class FailingProviderAdapter:
    """Adapter that simulates a provider failure with secret details."""

    async def exchange_code(
        self,
        *,
        code: str,
        redirect_uri: str,
        code_verifier: str,
        nonce: str,
        settings: Settings,
    ) -> VerifiedIdentity:
        """Raise a provider error that must not leak to clients."""

        _ = (code, redirect_uri, code_verifier, nonce, settings)
        raise IdentityProviderError("provider-secret-token")


async def _build_session_factory():
    """Create an isolated in-memory application database."""

    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    return engine, async_sessionmaker(engine, expire_on_commit=False)


async def _override_app(session_factory, settings: Settings) -> None:
    """Install FastAPI dependency overrides for an isolated test app."""

    async def override_get_db():
        async with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: settings


async def _provision_managed_account(session_factory, role: str) -> None:
    """Create a managed account with one active branch grant."""

    async with session_factory() as db:
        account = Account(
            id=f"account-{role}",
            display_name=f"{role.title()} User",
            normalized_email=f"{role}@example.test",
            managed_issuer=PROVIDER_BASE_URL,
            managed_subject="manager-subject",
            role=role,
            is_active=True,
        )
        branch = Branch(id="branch-main", display_name="Main Branch")
        grant = AccountBranchGrant(
            account_id=account.id,
            branch_id=branch.id,
            is_active=True,
        )
        db.add_all([account, branch, grant])
        await db.commit()


def _oidc_settings() -> Settings:
    """Return fully configured non-production OIDC settings."""

    return Settings(
        APP_ENV="acceptance",
        DATABASE_URL="sqlite+aiosqlite://",
        SESSION_COOKIE_SECURE=False,
        OIDC_ISSUER=PROVIDER_BASE_URL,
        OIDC_AUTHORIZATION_URL=f"{PROVIDER_BASE_URL}/authorize",
        OIDC_TOKEN_URL=f"{PROVIDER_BASE_URL}/token",
        OIDC_JWKS_URL=f"{PROVIDER_BASE_URL}/jwks",
        OIDC_CLIENT_ID="pulsefit-test",
        OIDC_CLIENT_SECRET=OIDC_CLIENT_VALUE,
    )


@pytest.mark.asyncio
async def test_preview_manifest_health_and_password_session_lifecycle(
    tmp_path: Path,
) -> None:
    """Verify preview contract, health, relative login, and sign-out.

    run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-005 AC-009
    Verifies fresh bootstrap credentials work through relative /api sign-in,
    /me, CSRF sign-out, signed-out /me, and repeat bootstrap remains stable.
    """

    manifest_path = (
        Path(__file__).resolve().parents[2] / "buildiq.preview.json"
    )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assertions.assertEqual(manifest["version"], 1)
    assertions.assertEqual(
        manifest["processes"],
        [
            {
                "type": "fastapi",
                "workdir": "backend",
                "entrypoint": "api.main:app",
                "healthPath": "/api/health",
            },
            {"type": "react", "workdir": "frontend"},
        ],
    )
    assertions.assertEqual(
        manifest["seed"],
        {
            "enabled": True,
            "command": "python -m api.seed_demo_access",
            "workdir": "backend",
            "showLoginCredentials": True,
        },
    )

    database_url = f"sqlite+aiosqlite:///{tmp_path / 'preview.db'}"
    settings = Settings(
        APP_ENV="preview",
        DATABASE_URL=database_url,
        SEED_INITIAL_LOGIN=True,
        SEED_ADMIN_EMAIL="demo@example.com",
        SEED_ADMIN_PASSWORD=PREVIEW_LOGIN_VALUE,
        SEED_ADMIN_ROLE="manager",
        SESSION_COOKIE_SECURE=False,
    )
    repeat_settings = Settings(
        APP_ENV="preview",
        DATABASE_URL=database_url,
        SEED_INITIAL_LOGIN=True,
        SEED_ADMIN_EMAIL="DEMO@example.com",
        SEED_ADMIN_PASSWORD=ROTATED_LOGIN_VALUE,
        SEED_ADMIN_ROLE="manager",
        SESSION_COOKIE_SECURE=False,
    )

    engine = create_async_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    await engine.dispose()

    assertions.assertEqual(
        await seed_initial_login(settings),
        "Initial login account created.",
    )
    assertions.assertEqual(
        await seed_initial_login(repeat_settings),
        "Initial login account already exists.",
    )

    engine = create_async_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    await _override_app(session_factory, settings)

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            health_response = await client.get("/api/health")
            assertions.assertEqual(health_response.status_code, 200)
            assertions.assertEqual(health_response.json(), {"status": "ok"})

            login_response = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "demo@example.com",
                    "password": PREVIEW_LOGIN_VALUE,
                },
            )
            assertions.assertEqual(login_response.status_code, 200)
            assertions.assertEqual(
                login_response.json()["defaultRoute"],
                "/management/reports",
            )

            me_response = await client.get("/api/v1/me")
            assertions.assertEqual(me_response.status_code, 200)
            me_payload = me_response.json()
            assertions.assertEqual(me_payload["role"], "manager")
            assertions.assertEqual(me_payload["allowedBranches"], [])

            logout_response = await client.post(
                "/api/v1/auth/logout",
                headers={"x-csrf-token": me_payload["csrfToken"]},
            )
            assertions.assertEqual(logout_response.status_code, 200)
            assertions.assertEqual(
                logout_response.json(),
                {"signedOut": True},
            )

            signed_out_response = await client.get("/api/v1/me")
            assertions.assertEqual(signed_out_response.status_code, 401)
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
async def test_managed_identity_redirect_mfa_and_sanitized_errors() -> None:
    """Verify managed identity adapter, staff MFA, and safe failures.

    run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-005 AC-009
    Verifies browser sign-in redirects to the provider, staff callbacks
    require MFA evidence, successful callbacks set an app session, and
    provider errors are sanitized.
    """

    engine, session_factory = await _build_session_factory()
    settings = _oidc_settings()
    await _provision_managed_account(session_factory, "manager")
    await _override_app(session_factory, settings)
    transport = ASGITransport(app=app)

    try:
        async with AsyncClient(
            transport=transport,
            base_url="http://testserver",
            follow_redirects=False,
        ) as client:
            sign_in_response = await client.get(
                "/api/v1/auth/sign-in?returnUrl=https://evil.example.test",
            )
            assertions.assertEqual(sign_in_response.status_code, 303)
            parsed_provider_url = urlparse(
                sign_in_response.headers["location"],
            )
            assertions.assertEqual(
                parsed_provider_url.netloc,
                "identity.example.test",
            )
            query = parse_qs(parsed_provider_url.query)
            assertions.assertEqual(query["redirect_uri"][0], (
                "http://testserver/api/v1/auth/callback"
            ))
            assertions.assertEqual(query["code_challenge_method"][0], "S256")
            state = query["state"][0]

            set_identity_adapter(ManagedIdentityAdapter(amr=()))
            missing_mfa_response = await client.get(
                f"/api/v1/auth/callback?code=provider-code&state={state}",
            )
            assertions.assertEqual(missing_mfa_response.status_code, 401)
            assertions.assertEqual(
                missing_mfa_response.json(),
                {"detail": "Managed sign-in failed."},
            )

        async with AsyncClient(
            transport=transport,
            base_url="http://testserver",
            follow_redirects=False,
        ) as client:
            sign_in_response = await client.get(
                "/api/v1/auth/sign-in?returnUrl=/management/reports",
            )
            state = parse_qs(
                urlparse(sign_in_response.headers["location"]).query,
            )["state"][0]
            set_identity_adapter(ManagedIdentityAdapter(acr="mfa"))
            callback_response = await client.get(
                f"/api/v1/auth/callback?code=provider-code&state={state}",
            )
            assertions.assertEqual(callback_response.status_code, 303)
            assertions.assertEqual(
                callback_response.headers["location"],
                "/management/reports",
            )
            me_response = await client.get("/api/v1/me")
            assertions.assertEqual(me_response.status_code, 200)
            assertions.assertEqual(me_response.json()["role"], "manager")

        async with AsyncClient(
            transport=transport,
            base_url="http://testserver",
            follow_redirects=False,
        ) as client:
            sign_in_response = await client.get("/api/v1/auth/sign-in")
            state = parse_qs(
                urlparse(sign_in_response.headers["location"]).query,
            )["state"][0]
            set_identity_adapter(FailingProviderAdapter())
            failed_response = await client.get(
                f"/api/v1/auth/callback?code=provider-code&state={state}",
            )
            assertions.assertEqual(failed_response.status_code, 401)
            assertions.assertEqual(
                failed_response.json(),
                {"detail": "Managed sign-in failed."},
            )
            assertions.assertNotIn(
                "provider-secret-token",
                failed_response.text,
            )
    finally:
        app.dependency_overrides.clear()
        set_identity_adapter(OidcHttpAdapter())
        await engine.dispose()


@pytest.mark.asyncio
async def test_production_excludes_preview_auth() -> None:
    """Verify production hides preview-only auth surfaces.

    run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-005 AC-009
    Verifies production excludes preview password sign-in and credential
    disclosure even when runtime seed values are present.
    """

    engine, session_factory = await _build_session_factory()
    settings = Settings(
        APP_ENV="production",
        DATABASE_URL="sqlite+aiosqlite://",
        SESSION_SECRET=PRODUCTION_SESSION_VALUE,
        PREVIEW_AUTH_ENABLED=False,
        SEED_ADMIN_EMAIL="admin@example.com",
        SEED_ADMIN_PASSWORD=PRODUCTION_LOGIN_VALUE,
        SEED_ADMIN_ROLE="manager",
        SHOW_LOGIN_CREDENTIALS=True,
        OIDC_ISSUER=PROVIDER_BASE_URL,
        OIDC_AUTHORIZATION_URL=f"{PROVIDER_BASE_URL}/authorize",
        OIDC_TOKEN_URL=f"{PROVIDER_BASE_URL}/token",
        OIDC_JWKS_URL=f"{PROVIDER_BASE_URL}/jwks",
        OIDC_CLIENT_ID="pulsefit-test",
        OIDC_CLIENT_SECRET=OIDC_CLIENT_VALUE,
    )
    await _override_app(session_factory, settings)

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="https://testserver",
        ) as client:
            login_response = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "admin@example.com",
                    "password": PRODUCTION_LOGIN_VALUE,
                },
            )
            initial_login_response = await client.get(
                "/api/v1/auth/initial-login",
            )

        assertions.assertEqual(login_response.status_code, 404)
        assertions.assertEqual(initial_login_response.status_code, 404)
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()
