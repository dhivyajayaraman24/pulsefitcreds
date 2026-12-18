"""Seed the initial preview login account."""

import asyncio
import sys
from dataclasses import dataclass
from typing import TextIO

from email_validator import EmailNotValidError, validate_email
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from api.config import Settings


class SeedConfigurationError(RuntimeError):
    """Raised when seed configuration is incomplete or invalid."""


@dataclass(frozen=True)
class SeedAccountConfig:
    """Validated settings required to seed a preview account."""

    email: str
    normalized_email: str
    password: str
    role: str
    force_reset: bool


def _normalize_seed_email(email: str) -> str:
    """Normalize an email address for unique local lookup."""

    return email.strip().casefold()


def _redacted_database_url(settings: Settings) -> str:
    """Return a database URL suitable for diagnostic messages."""

    try:
        return str(make_url(settings.effective_database_url).render_as_string(
            hide_password=True,
        ))
    except (ArgumentError, RuntimeError, ValueError):
        return "<invalid database url>"


def _validate_seed_config(settings: Settings) -> SeedAccountConfig | None:
    """Validate the environment-backed seed settings."""

    from api.db import AccountRole

    if settings.is_production:
        raise SeedConfigurationError(
            "Initial login seeding refuses to run in production.",
        )
    if not settings.seed_initial_login:
        return None

    missing = [
        name
        for name, value in (
            ("SEED_ADMIN_EMAIL", settings.seed_admin_email),
            ("SEED_ADMIN_PASSWORD", settings.seed_admin_password),
            ("SEED_ADMIN_ROLE", settings.seed_admin_role),
        )
        if value is None
    ]
    if missing:
        raise SeedConfigurationError(
            "Missing required seed configuration: " + ", ".join(missing),
        )

    try:
        email_info = validate_email(
            settings.seed_admin_email,
            check_deliverability=False,
        )
    except EmailNotValidError as exc:
        raise SeedConfigurationError(
            "SEED_ADMIN_EMAIL must be a valid email address.",
        ) from exc

    role_values = {role.value for role in AccountRole}
    if settings.seed_admin_role not in role_values:
        raise SeedConfigurationError(
            "SEED_ADMIN_ROLE must be one of: "
            + ", ".join(sorted(role_values)),
        )

    password = settings.seed_admin_password
    if password is None:
        raise SeedConfigurationError("SEED_ADMIN_PASSWORD is required.")

    return SeedAccountConfig(
        email=email_info.normalized,
        normalized_email=_normalize_seed_email(email_info.normalized),
        password=password.get_secret_value(),
        role=settings.seed_admin_role,
        force_reset=settings.seed_admin_force_reset,
    )


async def _prepare_preview_sqlite(
    engine: AsyncEngine,
    settings: Settings,
) -> None:
    """Create local SQLite preview tables when no database URL was supplied."""

    from api.db import Base

    if settings.database_url:
        return

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)


async def seed_initial_login(settings: Settings) -> str:
    """Create or update the configured initial login account."""

    seed_config = _validate_seed_config(settings)
    if seed_config is None:
        return "Initial login seeding is disabled."

    from api.db import Account, AccountPassword, create_engine
    from api.security import hash_preview_password

    engine = create_engine(settings)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        await _prepare_preview_sqlite(engine, settings)
        async with session_factory() as session, session.begin():
            result = await session.execute(
                select(Account, AccountPassword)
                .outerjoin(
                    AccountPassword,
                    AccountPassword.account_id == Account.id,
                )
                .where(
                    Account.normalized_email
                    == seed_config.normalized_email,
                )
            )
            row = result.one_or_none()
            if row is None:
                account = Account(
                    display_name=seed_config.email,
                    normalized_email=seed_config.normalized_email,
                    managed_issuer=None,
                    managed_subject=None,
                    role=seed_config.role,
                    is_active=True,
                )
                session.add(account)
                await session.flush()
                session.add(
                    AccountPassword(
                        account_id=account.id,
                        password_hash=hash_preview_password(
                            seed_config.password,
                        ),
                    ),
                )
                return "Initial login account created."

            account, account_password = row
            if seed_config.force_reset:
                if account_password is None:
                    session.add(
                        AccountPassword(
                            account_id=account.id,
                            password_hash=hash_preview_password(
                                seed_config.password,
                            ),
                        ),
                    )
                else:
                    account_password.password_hash = hash_preview_password(
                        seed_config.password,
                    )
                return "Initial login account password rotated."

            return "Initial login account already exists."
    finally:
        await engine.dispose()


def _write_error(
    stderr: TextIO,
    message: str,
    settings: Settings | None = None,
) -> None:
    """Write a sanitized actionable error message."""

    if settings is None:
        stderr.write(f"Seed initial login failed: {message}\n")
        return

    stderr.write(
        "Seed initial login failed for database "
        f"{_redacted_database_url(settings)}: {message}\n",
    )


async def run_seed(stderr: TextIO = sys.stderr) -> int:
    """Run the seed command and return a process exit code."""

    try:
        settings = Settings()
    except ValidationError:
        _write_error(
            stderr,
            "invalid environment configuration; check seed settings.",
        )
        return 2

    try:
        message = await seed_initial_login(settings)
    except SeedConfigurationError as exc:
        _write_error(stderr, str(exc), settings)
        return 2
    except IntegrityError as exc:
        _write_error(
            stderr,
            "unique account constraint failed; check normalized email.",
            settings,
        )
        if exc.__cause__ is not None:
            stderr.write("Database rejected the transaction safely.\n")
        return 1
    except (OSError, SQLAlchemyError) as exc:
        _write_error(
            stderr,
            "database, migration, or permission error; verify migrations "
            "and database privileges.",
            settings,
        )
        if exc.__cause__ is not None:
            stderr.write("Underlying database details were redacted.\n")
        return 1

    stderr.write(f"{message}\n")
    return 0


def main() -> int:
    """Entrypoint for python -m api.seed_demo_access."""

    return asyncio.run(run_seed())


if __name__ == "__main__":
    raise SystemExit(main())
