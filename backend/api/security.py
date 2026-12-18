"""Security helpers for sessions, CSRF, and preview passwords."""

import base64
import hashlib
import hmac
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.config import Settings
from api.db import Account, AppSession, now_utc

_PASSWORD_HASHER = PasswordHasher()


def normalize_email(email: str) -> str:
    """Normalize an email address for unique local lookup."""

    return email.strip().casefold()


def hash_preview_password(password: str) -> str:
    """Hash a preview-only password with Argon2id."""

    return _PASSWORD_HASHER.hash(password)


def verify_preview_password(password: str, password_hash: str) -> bool:
    """Verify a preview-only password hash."""

    try:
        return _PASSWORD_HASHER.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def generate_token(byte_count: int = 32) -> str:
    """Return a URL-safe random token."""

    return secrets.token_urlsafe(byte_count)


def hash_token(token: str) -> str:
    """Hash a bearer token before persistence."""

    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def code_challenge(verifier: str) -> str:
    """Return a PKCE S256 challenge for a verifier."""

    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def constant_time_equal(left: str, right: str) -> bool:
    """Compare two security tokens without data-dependent timing."""

    return hmac.compare_digest(left, right)


async def create_session(
    db: AsyncSession,
    account: Account,
    settings: Settings,
) -> tuple[str, AppSession]:
    """Create and persist a server-side browser session."""

    raw_token = generate_token()
    session = AppSession(
        account_id=account.id,
        token_hash=hash_token(raw_token),
        csrf_token=generate_token(),
        expires_at=now_utc() + timedelta(minutes=settings.session_ttl_minutes),
    )
    db.add(session)
    await db.flush()
    return raw_token, session


def set_session_cookie(
    response: Response,
    token: str,
    settings: Settings,
) -> None:
    """Attach a bounded HttpOnly session cookie to the response."""

    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_minutes * 60,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    """Clear the browser session cookie."""

    response.delete_cookie(
        key=settings.session_cookie_name,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )


async def get_session_from_request(
    request: Request,
    db: AsyncSession,
    settings: Settings,
) -> AppSession | None:
    """Load the active server session attached to the request cookie."""

    raw_token = request.cookies.get(settings.session_cookie_name)
    if not raw_token:
        return None

    token_hash = hash_token(raw_token)
    result = await db.execute(
        select(AppSession).where(
            AppSession.token_hash == token_hash,
            AppSession.revoked_at.is_(None),
            AppSession.expires_at > now_utc(),
        ),
    )
    return result.scalar_one_or_none()


async def revoke_session(app_session: AppSession) -> None:
    """Mark a session revoked."""

    app_session.revoked_at = now_utc()


def require_csrf(request: Request, app_session: AppSession) -> None:
    """Enforce a double-submit CSRF token for browser writes."""

    supplied = request.headers.get("x-csrf-token")
    if not supplied or not constant_time_equal(
        supplied,
        app_session.csrf_token,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF verification failed.",
        )
