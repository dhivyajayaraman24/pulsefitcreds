"""Tests for managed identity session lifecycle."""

from unittest import TestCase
from urllib.parse import parse_qs, urlparse

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from api.auth import get_settings
from api.config import Settings
from api.db import Account, AccountBranchGrant, Base, Branch, get_db, now_utc
from api.identity import (
    OidcHttpAdapter,
    VerifiedIdentity,
    set_identity_adapter,
)
from api.main import app

assertions = TestCase()
TEST_PROVIDER_BASE_URL = "https://identity.example.test"
TEST_OIDC_CLIENT_VALUE = "test-fixture"


class ProvisionedIdentityAdapter:
    """Test adapter that returns the already provisioned managed subject."""

    async def exchange_code(
        self,
        *,
        code: str,
        redirect_uri: str,
        code_verifier: str,
        nonce: str,
        settings: Settings,
    ) -> VerifiedIdentity:
        """Return verified claims without contacting a live provider."""

        _ = (code, redirect_uri, code_verifier, settings)
        return VerifiedIdentity(
            issuer=TEST_PROVIDER_BASE_URL,
            subject="manager-subject",
            auth_time=int(now_utc().timestamp()),
            nonce=nonce,
            amr=("mfa",),
        )


@pytest.mark.asyncio
async def test_managed_identity_session_me_and_logout_lifecycle() -> None:
    """Verify managed session lifecycle.

    run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-002
    AC-002 verifies a provisioned managed identity establishes an app
    session, /me returns the role home, and logout clears the session.
    """

    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    settings = Settings(
        APP_ENV="acceptance",
        DATABASE_URL="sqlite+aiosqlite://",
        SESSION_COOKIE_SECURE=True,
        OIDC_ISSUER=TEST_PROVIDER_BASE_URL,
        OIDC_AUTHORIZATION_URL=f"{TEST_PROVIDER_BASE_URL}/authorize",
        OIDC_TOKEN_URL=f"{TEST_PROVIDER_BASE_URL}/token",
        OIDC_JWKS_URL=f"{TEST_PROVIDER_BASE_URL}/jwks",
        OIDC_CLIENT_ID="pulsefit-test",
        OIDC_CLIENT_SECRET=TEST_OIDC_CLIENT_VALUE,
    )

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with session_factory() as db:
        account = Account(
            id="account-manager-1",
            display_name="Maya Manager",
            normalized_email="maya@example.test",
            managed_issuer=TEST_PROVIDER_BASE_URL,
            managed_subject="manager-subject",
            role="manager",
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

    async def override_get_db():
        async with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: settings
    set_identity_adapter(ProvisionedIdentityAdapter())

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="https://testserver",
            follow_redirects=False,
        ) as client:
            sign_in_response = await client.get(
                "/api/v1/auth/sign-in?returnUrl=/management/reports",
            )
            assertions.assertEqual(sign_in_response.status_code, 303)
            location = sign_in_response.headers["location"]
            state = parse_qs(urlparse(location).query)["state"][0]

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
            me_payload = me_response.json()
            assertions.assertEqual(
                me_payload["accountId"],
                "account-manager-1",
            )
            assertions.assertEqual(me_payload["role"], "manager")
            assertions.assertEqual(
                me_payload["defaultRoute"],
                "/management/reports",
            )
            assertions.assertEqual(
                me_payload["allowedBranches"],
                [{"id": "branch-main", "displayName": "Main Branch"}],
            )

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
        set_identity_adapter(OidcHttpAdapter())
