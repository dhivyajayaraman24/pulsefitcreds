"""Runtime configuration for the PulseFitCreds API."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "preview", "acceptance", "production"]


def _preview_session_fallback() -> str:
    """Return the deterministic preview-only fallback signing key."""

    return "preview-session-secret-change-me"


class Settings(BaseSettings):
    """Environment-backed API settings."""

    app_env: Environment = Field(default="preview", alias="APP_ENV")
    database_url: str | None = Field(default=None, alias="DATABASE_URL")
    session_secret: str = Field(
        default_factory=_preview_session_fallback,
        alias="SESSION_SECRET",
    )
    session_cookie_name: str = Field(
        default="pulsefit_session",
        alias="SESSION_COOKIE_NAME",
    )
    session_cookie_secure: bool = Field(
        default=True,
        alias="SESSION_COOKIE_SECURE",
    )
    session_ttl_minutes: int = Field(
        default=480,
        ge=5,
        le=1440,
        alias="SESSION_TTL_MINUTES",
    )
    preview_auth_enabled: bool = Field(
        default=True,
        alias="PREVIEW_AUTH_ENABLED",
    )
    seed_initial_login: bool = Field(
        default=False,
        alias="SEED_INITIAL_LOGIN",
    )
    seed_admin_email: str | None = Field(
        default=None,
        alias="SEED_ADMIN_EMAIL",
    )
    seed_admin_password: SecretStr | None = Field(
        default=None,
        alias="SEED_ADMIN_PASSWORD",
    )
    seed_admin_role: str | None = Field(
        default=None,
        alias="SEED_ADMIN_ROLE",
    )
    seed_admin_force_reset: bool = Field(
        default=False,
        alias="SEED_ADMIN_FORCE_RESET",
    )
    show_login_credentials: bool = Field(
        default=False,
        alias="SHOW_LOGIN_CREDENTIALS",
    )
    oidc_issuer: str | None = Field(default=None, alias="OIDC_ISSUER")
    oidc_authorization_url: str | None = Field(
        default=None,
        alias="OIDC_AUTHORIZATION_URL",
    )
    oidc_token_url: str | None = Field(default=None, alias="OIDC_TOKEN_URL")
    oidc_jwks_url: str | None = Field(default=None, alias="OIDC_JWKS_URL")
    oidc_client_id: str | None = Field(default=None, alias="OIDC_CLIENT_ID")
    oidc_client_secret: str | None = Field(
        default=None,
        alias="OIDC_CLIENT_SECRET",
    )
    oidc_redirect_path: str = Field(
        default="/api/v1/auth/callback",
        alias="OIDC_REDIRECT_PATH",
    )
    oidc_staff_mfa_value: str = Field(
        default="mfa",
        alias="OIDC_STAFF_MFA_VALUE",
    )
    oidc_max_auth_age_seconds: int = Field(
        default=3600,
        ge=60,
        le=86400,
        alias="OIDC_MAX_AUTH_AGE_SECONDS",
    )
    oidc_timeout_seconds: float = Field(
        default=5.0,
        ge=1.0,
        le=15.0,
        alias="OIDC_TIMEOUT_SECONDS",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        populate_by_name=True,
    )

    @field_validator("app_env")
    @classmethod
    def normalize_environment(cls, value: str) -> str:
        """Normalize environment names used by deploy targets."""

        normalized = value.lower()
        if normalized == "dev":
            return "development"
        return normalized

    @property
    def is_production(self) -> bool:
        """Return whether production safety rules must apply."""

        return self.app_env == "production"

    @property
    def is_preview_environment(self) -> bool:
        """Return whether preview-only auth paths may be enabled."""

        return self.app_env in {"development", "preview", "acceptance"}

    @property
    def effective_database_url(self) -> str:
        """Return the configured database URL or local preview fallback."""

        if self.database_url:
            return self.database_url
        if self.is_production:
            raise RuntimeError("DATABASE_URL is required in production.")

        sqlite_path = Path(__file__).resolve().parents[1] / "pulsefit.db"
        return f"sqlite+aiosqlite:///{sqlite_path}"

    @property
    def oidc_configured(self) -> bool:
        """Return whether all required OIDC provider settings are present."""

        required = (
            self.oidc_issuer,
            self.oidc_authorization_url,
            self.oidc_token_url,
            self.oidc_jwks_url,
            self.oidc_client_id,
            self.oidc_client_secret,
        )
        return all(required)

    def validate_startup(self) -> None:
        """Fail closed when production is missing required configuration."""

        if not self.is_production:
            return

        if not self.database_url:
            raise RuntimeError("DATABASE_URL is required in production.")
        if self.session_secret == _preview_session_fallback():
            raise RuntimeError("SESSION_SECRET is required in production.")
        if self.preview_auth_enabled:
            raise RuntimeError(
                "Preview password auth is disabled in production.",
            )
        if not self.oidc_configured:
            raise RuntimeError("Complete OIDC configuration is required.")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings for dependency injection."""

    settings = Settings()
    settings.validate_startup()
    return settings
