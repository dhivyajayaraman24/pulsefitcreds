"""Authentication routes and authorization dependencies."""

from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.config import Settings, get_settings
from api.db import (
    Account,
    AccountBranchGrant,
    AccountPassword,
    AccountRole,
    AppSession,
    Branch,
    get_db,
    load_active_account,
)
from api.identity import begin_oidc_sign_in, complete_oidc_callback
from api.security import (
    clear_session_cookie,
    create_session,
    get_session_from_request,
    normalize_email,
    require_csrf,
    revoke_session,
    set_session_cookie,
    verify_preview_password,
)

ROLE_HOMES: dict[str, str] = {
    "member": "/member/membership",
    "desk": "/staff/verification",
    "trainer": "/staff/assigned-classes",
    "manager": "/management/reports",
}


router = APIRouter(prefix="/api/v1", tags=["auth"])


class BranchReference(BaseModel):
    """Branch reference returned to authenticated clients."""

    id: str
    display_name: str = Field(alias="displayName")


class MeResponse(BaseModel):
    """Current authenticated account response."""

    account_id: str = Field(alias="accountId")
    display_name: str = Field(alias="displayName")
    role: Literal["member", "desk", "trainer", "manager"]
    allowed_branches: list[BranchReference] = Field(alias="allowedBranches")
    default_route: str = Field(alias="defaultRoute")
    csrf_token: str = Field(alias="csrfToken")


class LoginRequest(BaseModel):
    """Preview-only password login command."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class LoginResponse(BaseModel):
    """Preview login response."""

    account_id: str = Field(alias="accountId")
    default_route: str = Field(alias="defaultRoute")
    csrf_token: str = Field(alias="csrfToken")


class LogoutResponse(BaseModel):
    """Logout response."""

    signed_out: bool = Field(alias="signedOut")


class InitialLoginResponse(BaseModel):
    """Preview-only initial login credential disclosure."""

    email: EmailStr
    role: Literal["member", "desk", "trainer", "manager"]
    password: str


async def get_current_session(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AppSession:
    """Return the active session or reject the request."""

    app_session = await get_session_from_request(request, db, settings)
    if app_session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return app_session


async def get_current_account(
    app_session: Annotated[AppSession, Depends(get_current_session)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Account:
    """Return the active local account for the current session."""

    account = await load_active_account(db, app_session.account_id)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return account


async def _branch_references(
    db: AsyncSession,
    account_id: str,
) -> list[BranchReference]:
    """Load current active branch grants for an account."""

    result = await db.execute(
        select(Branch)
        .join(
            AccountBranchGrant,
            AccountBranchGrant.branch_id == Branch.id,
        )
        .where(
            AccountBranchGrant.account_id == account_id,
            AccountBranchGrant.is_active.is_(True),
            Branch.is_active.is_(True),
        )
        .order_by(Branch.display_name)
    )
    return [
        BranchReference(id=branch.id, displayName=branch.display_name)
        for branch in result.scalars().all()
    ]


def _me_response(
    account: Account,
    branches: list[BranchReference],
    app_session: AppSession,
) -> MeResponse:
    """Build the authenticated account response."""

    default_route = ROLE_HOMES[account.role]
    return MeResponse(
        accountId=account.id,
        displayName=account.display_name,
        role=account.role,
        allowedBranches=branches,
        defaultRoute=default_route,
        csrfToken=app_session.csrf_token,
    )


@router.get(
    "/me",
    response_model=MeResponse,
    summary="Return the current authenticated account",
)
async def me(
    account: Annotated[Account, Depends(get_current_account)],
    app_session: Annotated[AppSession, Depends(get_current_session)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MeResponse:
    """Return the current account and locally authorized branches."""

    branches = await _branch_references(db, account.id)
    return _me_response(account, branches, app_session)


@router.post(
    "/auth/login",
    response_model=LoginResponse,
    summary="Start a preview-only local password session",
)
async def login(
    payload: LoginRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> LoginResponse:
    """Verify preview credentials and establish a local session."""

    if settings.is_production or not settings.preview_auth_enabled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not found.",
        )

    normalized_email = normalize_email(payload.email)
    result = await db.execute(
        select(Account, AccountPassword)
        .join(AccountPassword, AccountPassword.account_id == Account.id)
        .where(
            Account.normalized_email == normalized_email,
            Account.is_active.is_(True),
        )
    )
    row = result.one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )

    account, account_password = row
    if not verify_preview_password(
        payload.password,
        account_password.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )

    token, app_session = await create_session(db, account, settings)
    await db.commit()
    set_session_cookie(response, token, settings)
    return LoginResponse(
        accountId=account.id,
        defaultRoute=ROLE_HOMES[account.role],
        csrfToken=app_session.csrf_token,
    )


@router.post(
    "/auth/logout",
    response_model=LogoutResponse,
    summary="Revoke the current browser session",
)
async def logout(
    request: Request,
    response: Response,
    app_session: Annotated[AppSession, Depends(get_current_session)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> LogoutResponse:
    """Safely revoke the current session and clear the cookie."""

    require_csrf(request, app_session)
    await revoke_session(app_session)
    await db.commit()
    clear_session_cookie(response, settings)
    return LogoutResponse(signedOut=True)


@router.get(
    "/auth/sign-in",
    summary="Start managed identity sign-in",
)
async def sign_in(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    """Redirect browser navigation to the configured OIDC provider."""

    return await begin_oidc_sign_in(request, db, settings)


@router.get(
    "/auth/callback",
    summary="Complete managed identity sign-in",
)
async def callback(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    """Map a verified managed identity to a local account session."""

    return await complete_oidc_callback(request, db, settings)


@router.get(
    "/auth/initial-login",
    response_model=InitialLoginResponse,
    summary="Return preview-only initial login credentials",
)
async def initial_login(
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
) -> InitialLoginResponse:
    """Return configured seed credentials only in approved preview modes."""

    response.headers["Cache-Control"] = "no-store"
    if (
        not settings.show_login_credentials
        or settings.is_production
        or not settings.is_preview_environment
        or settings.seed_admin_email is None
        or settings.seed_admin_password is None
        or settings.seed_admin_role not in {role.value for role in AccountRole}
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not found.",
        )

    return InitialLoginResponse(
        email=settings.seed_admin_email,
        role=settings.seed_admin_role,
        password=settings.seed_admin_password.get_secret_value(),
    )
