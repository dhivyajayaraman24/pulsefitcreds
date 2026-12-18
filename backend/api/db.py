"""Database models and session helpers for access control."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    String,
    UniqueConstraint,
    select,
)
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from api.config import Settings, get_settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base class for ORM models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class AccountRole(str, Enum):
    """Locally authoritative account roles."""

    MEMBER = "member"
    DESK = "desk"
    TRAINER = "trainer"
    MANAGER = "manager"


def new_id() -> str:
    """Return a stable opaque identifier."""

    return str(uuid4())


def now_utc() -> datetime:
    """Return the current timezone-aware UTC timestamp."""

    return datetime.now(UTC)


class Account(Base):
    """Provisioned local account used for authorization."""

    __tablename__ = "account"
    __table_args__ = (
        UniqueConstraint(
            "managed_issuer",
            "managed_subject",
            name="uq_account_managed_identity",
        ),
        CheckConstraint(
            "role in ('member', 'desk', 'trainer', 'manager')",
            name="valid_role",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=new_id,
    )
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    normalized_email: Mapped[str | None] = mapped_column(
        String(320),
        nullable=True,
        unique=True,
    )
    managed_issuer: Mapped[str | None] = mapped_column(String(512))
    managed_subject: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(24), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=now_utc,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=now_utc,
        onupdate=now_utc,
    )


class Branch(Base):
    """Stable branch reference for scoped authorization."""

    __tablename__ = "branch"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=now_utc,
    )


class AccountBranchGrant(Base):
    """Current branch grant for an account."""

    __tablename__ = "account_branch_grant"
    __table_args__ = (
        UniqueConstraint(
            "account_id",
            "branch_id",
            name="uq_account_branch_grant_account_branch",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=new_id,
    )
    account_id: Mapped[str] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"),
        nullable=False,
    )
    branch_id: Mapped[str] = mapped_column(
        ForeignKey("branch.id", ondelete="CASCADE"),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=now_utc,
    )


class AccountPassword(Base):
    """Preview-only app-owned password hash."""

    __tablename__ = "account_password"

    account_id: Mapped[str] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"),
        primary_key=True,
    )
    password_hash: Mapped[str] = mapped_column(String(512), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=now_utc,
    )


class AppSession(Base):
    """Server-owned browser session."""

    __tablename__ = "app_session"
    __table_args__ = (
        Index("ix_app_session_token_hash", "token_hash", unique=True),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=new_id,
    )
    account_id: Mapped[str] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    csrf_token: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=now_utc,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )


class OidcTransaction(Base):
    """OIDC authorization transaction bound to a browser callback."""

    __tablename__ = "oidc_transaction"
    __table_args__ = (
        Index("ix_oidc_transaction_state_hash", "state_hash", unique=True),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=new_id,
    )
    state_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    nonce_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    code_verifier_hash: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    redirect_path: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=now_utc,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    consumed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )


def _normalize_database_url(url: str) -> str:
    """Convert common PostgreSQL URLs to SQLAlchemy async driver URLs."""

    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    return url


def create_engine(settings: Settings | None = None) -> AsyncEngine:
    """Create the async SQLAlchemy engine for the active environment."""

    active_settings = settings or get_settings()
    url = _normalize_database_url(active_settings.effective_database_url)
    connect_args: dict[str, Any] = {}
    if url.startswith("sqlite+aiosqlite"):
        connect_args["check_same_thread"] = False

    return create_async_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_application_engine() -> AsyncEngine:
    """Return the lazily initialized application database engine."""

    global _engine
    if _engine is None:
        _engine = create_engine()
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return the lazily initialized application session factory."""

    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            get_application_engine(),
            expire_on_commit=False,
        )
    return _session_factory


async def get_db() -> AsyncIterator[AsyncSession]:
    """Yield a request-scoped database session."""

    async with get_session_factory()() as session:
        yield session


async def initialize_database() -> None:
    """Create local preview SQLite tables for smokeable previews."""

    settings = get_settings()
    if settings.database_url or settings.is_production:
        return

    async with get_application_engine().begin() as connection:
        await connection.run_sync(Base.metadata.create_all)


async def load_active_account(
    session: AsyncSession,
    account_id: str,
) -> Account | None:
    """Load an active account by ID."""

    result = await session.execute(
        select(Account).where(
            Account.id == account_id,
            Account.is_active.is_(True),
        ),
    )
    return result.scalar_one_or_none()
