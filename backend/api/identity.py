"""Managed identity adapter and OIDC browser redirect flow."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from jwt import PyJWKClient, PyJWKClientError, PyJWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from api.config import Settings
from api.db import Account, OidcTransaction, now_utc
from api.security import (
    code_challenge,
    create_session,
    generate_token,
    hash_token,
    set_session_cookie,
)


@dataclass(frozen=True)
class VerifiedIdentity:
    """Provider identity claims after verification."""

    issuer: str
    subject: str
    auth_time: int
    nonce: str
    amr: tuple[str, ...]
    acr: str | None = None


class IdentityProviderAdapter(Protocol):
    """Managed identity provider boundary."""

    async def exchange_code(
        self,
        *,
        code: str,
        redirect_uri: str,
        code_verifier: str,
        nonce: str,
        settings: Settings,
    ) -> VerifiedIdentity:
        """Exchange an authorization code for a verified identity."""


class OidcHttpAdapter:
    """OIDC authorization-code adapter using server-side token exchange."""

    async def exchange_code(
        self,
        *,
        code: str,
        redirect_uri: str,
        code_verifier: str,
        nonce: str,
        settings: Settings,
    ) -> VerifiedIdentity:
        """Exchange a callback code and verify the returned ID token."""

        if not settings.oidc_configured:
            raise IdentityConfigurationError

        timeout = httpx.Timeout(settings.oidc_timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout) as client:
            token_response = await client.post(
                settings.oidc_token_url or "",
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": redirect_uri,
                    "client_id": settings.oidc_client_id,
                    "client_secret": settings.oidc_client_secret,
                    "code_verifier": code_verifier,
                },
                headers={"Accept": "application/json"},
            )

        if token_response.status_code >= 400:
            raise IdentityProviderError

        try:
            token_payload = token_response.json()
        except ValueError as exc:
            raise IdentityProviderError from exc
        if not isinstance(token_payload, dict):
            raise IdentityProviderError

        id_token = token_payload.get("id_token")
        if not isinstance(id_token, str):
            raise IdentityProviderError

        try:
            claims = await run_in_threadpool(
                _verify_id_token,
                id_token,
                settings,
            )
        except (PyJWKClientError, PyJWTError) as exc:
            raise IdentityProviderError from exc
        if claims.get("nonce") != nonce:
            raise IdentityProviderError

        auth_time = claims.get("auth_time")
        subject = claims.get("sub")
        issuer = claims.get("iss")
        if not isinstance(auth_time, int):
            raise IdentityProviderError
        if not isinstance(subject, str) or not isinstance(issuer, str):
            raise IdentityProviderError

        amr_claim = claims.get("amr", [])
        amr = tuple(amr_claim) if isinstance(amr_claim, list) else ()
        acr_claim = claims.get("acr")
        acr = acr_claim if isinstance(acr_claim, str) else None
        return VerifiedIdentity(
            issuer=issuer,
            subject=subject,
            auth_time=auth_time,
            nonce=nonce,
            amr=amr,
            acr=acr,
        )


class IdentityConfigurationError(Exception):
    """Raised when managed identity is not configured."""


class IdentityProviderError(Exception):
    """Raised when the provider callback cannot be verified."""


_identity_adapter: IdentityProviderAdapter = OidcHttpAdapter()


def set_identity_adapter(adapter: IdentityProviderAdapter) -> None:
    """Inject an identity adapter for tests or selected providers."""

    global _identity_adapter
    _identity_adapter = adapter


def _verify_id_token(token: str, settings: Settings) -> dict[str, object]:
    """Verify JWT signature and standard OIDC claims."""

    jwks_client = PyJWKClient(settings.oidc_jwks_url or "")
    signing_key = jwks_client.get_signing_key_from_jwt(token)
    return jwt.decode(
        token,
        signing_key.key,
        algorithms=["RS256", "ES256"],
        audience=settings.oidc_client_id,
        issuer=settings.oidc_issuer,
        options={"require": ["iss", "sub", "aud", "exp", "iat", "nonce"]},
    )


def _safe_return_path(raw_return_url: str | None) -> str:
    """Allow only relative in-app return paths."""

    if not raw_return_url:
        return "/"
    if not raw_return_url.startswith("/") or raw_return_url.startswith("//"):
        return "/"
    if "://" in raw_return_url:
        return "/"
    return raw_return_url


def _callback_url(request: Request, settings: Settings) -> str:
    """Build the absolute callback URL from the current request origin."""

    return str(request.url_for("callback")).replace(
        settings.oidc_redirect_path,
        settings.oidc_redirect_path,
    )


async def begin_oidc_sign_in(
    request: Request,
    db: AsyncSession,
    settings: Settings,
) -> Response:
    """Persist an OIDC transaction and redirect to the provider."""

    if not settings.oidc_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Managed sign-in is unavailable.",
        )

    return_path = _safe_return_path(request.query_params.get("returnUrl"))
    state = generate_token()
    nonce = generate_token()
    code_verifier = generate_token(48)
    transaction = OidcTransaction(
        state_hash=hash_token(state),
        nonce_hash=hash_token(nonce),
        code_verifier_hash=hash_token(code_verifier),
        redirect_path=return_path,
        expires_at=now_utc() + timedelta(minutes=10),
    )
    db.add(transaction)
    await db.commit()

    params = {
        "response_type": "code",
        "client_id": settings.oidc_client_id,
        "redirect_uri": _callback_url(request, settings),
        "scope": "openid profile email",
        "state": state,
        "nonce": nonce,
        "code_challenge": code_challenge(code_verifier),
        "code_challenge_method": "S256",
    }
    location = f"{settings.oidc_authorization_url}?{urlencode(params)}"
    response = RedirectResponse(
        location,
        status_code=status.HTTP_303_SEE_OTHER,
    )
    response.set_cookie(
        key="pulsefit_oidc",
        value=f"{nonce}.{code_verifier}",
        max_age=600,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/api/v1/auth/callback",
    )
    return response


async def complete_oidc_callback(
    request: Request,
    db: AsyncSession,
    settings: Settings,
) -> Response:
    """Verify callback transaction and establish an app session."""

    code = request.query_params.get("code")
    state = request.query_params.get("state")
    cookie_value = request.cookies.get("pulsefit_oidc")
    if not code or not state or not cookie_value:
        raise _safe_identity_error()

    try:
        nonce, code_verifier = cookie_value.split(".", 1)
    except ValueError as exc:
        raise _safe_identity_error() from exc

    result = await db.execute(
        select(OidcTransaction).where(
            OidcTransaction.state_hash == hash_token(state),
            OidcTransaction.consumed_at.is_(None),
            OidcTransaction.expires_at > now_utc(),
        ),
    )
    transaction = result.scalar_one_or_none()
    if transaction is None:
        raise _safe_identity_error()
    if transaction.nonce_hash != hash_token(nonce):
        raise _safe_identity_error()
    if transaction.code_verifier_hash != hash_token(code_verifier):
        raise _safe_identity_error()

    try:
        identity = await _identity_adapter.exchange_code(
            code=code,
            redirect_uri=_callback_url(request, settings),
            code_verifier=code_verifier,
            nonce=nonce,
            settings=settings,
        )
    except IdentityConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Managed sign-in is unavailable.",
        ) from exc
    except (httpx.HTTPError, IdentityProviderError) as exc:
        raise _safe_identity_error() from exc

    account = await _account_for_identity(db, identity)
    if account is None:
        raise _safe_identity_error()
    _require_fresh_identity(identity, account, settings)

    token, _app_session = await create_session(db, account, settings)
    transaction.consumed_at = now_utc()
    await db.commit()

    redirect_response = RedirectResponse(
        transaction.redirect_path,
        status_code=status.HTTP_303_SEE_OTHER,
    )
    set_session_cookie(redirect_response, token, settings)
    redirect_response.delete_cookie(
        key="pulsefit_oidc",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
        path="/api/v1/auth/callback",
    )
    return redirect_response


async def _account_for_identity(
    db: AsyncSession,
    identity: VerifiedIdentity,
) -> Account | None:
    """Map a provider issuer and subject to an active local account."""

    result = await db.execute(
        select(Account).where(
            Account.managed_issuer == identity.issuer,
            Account.managed_subject == identity.subject,
            Account.is_active.is_(True),
        ),
    )
    return result.scalar_one_or_none()


def _require_fresh_identity(
    identity: VerifiedIdentity,
    account: Account,
    settings: Settings,
) -> None:
    """Enforce callback freshness and staff MFA evidence."""

    age_seconds = now_utc().timestamp() - identity.auth_time
    if age_seconds > settings.oidc_max_auth_age_seconds:
        raise _safe_identity_error()
    if account.role != "member":
        mfa_evidence = settings.oidc_staff_mfa_value
        if mfa_evidence not in identity.amr and identity.acr != mfa_evidence:
            raise _safe_identity_error()


def _safe_identity_error() -> HTTPException:
    """Return a sanitized identity failure."""

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Managed sign-in failed.",
    )
