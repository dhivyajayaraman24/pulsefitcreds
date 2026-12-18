"""Create access, session, and managed identity tables.

Revision ID: 0001_access
Revises:
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_access"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create access-control persistence tables."""

    op.create_table(
        "account",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("display_name", sa.String(length=160), nullable=False),
        sa.Column("normalized_email", sa.String(length=320), nullable=True),
        sa.Column("managed_issuer", sa.String(length=512), nullable=True),
        sa.Column("managed_subject", sa.String(length=255), nullable=True),
        sa.Column("role", sa.String(length=24), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "role in ('member', 'desk', 'trainer', 'manager')",
            name="ck_account_valid_role",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_account"),
        sa.UniqueConstraint(
            "managed_issuer",
            "managed_subject",
            name="uq_account_managed_identity",
        ),
        sa.UniqueConstraint(
            "normalized_email",
            name="uq_account_normalized_email",
        ),
    )
    op.create_table(
        "branch",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=160), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_branch"),
    )
    op.create_table(
        "account_branch_grant",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("branch_id", sa.String(length=64), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name="fk_account_branch_grant_account_id_account",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["branch_id"],
            ["branch.id"],
            name="fk_account_branch_grant_branch_id_branch",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_account_branch_grant"),
        sa.UniqueConstraint(
            "account_id",
            "branch_id",
            name="uq_account_branch_grant_account_branch",
        ),
    )
    op.create_table(
        "account_password",
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("password_hash", sa.String(length=512), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name="fk_account_password_account_id_account",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("account_id", name="pk_account_password"),
    )
    op.create_table(
        "app_session",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("csrf_token", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name="fk_app_session_account_id_account",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_app_session"),
    )
    op.create_index(
        "ix_app_session_token_hash",
        "app_session",
        ["token_hash"],
        unique=True,
    )
    op.create_table(
        "oidc_transaction",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("state_hash", sa.String(length=128), nullable=False),
        sa.Column("nonce_hash", sa.String(length=128), nullable=False),
        sa.Column("code_verifier_hash", sa.String(length=128), nullable=False),
        sa.Column("redirect_path", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_oidc_transaction"),
    )
    op.create_index(
        "ix_oidc_transaction_state_hash",
        "oidc_transaction",
        ["state_hash"],
        unique=True,
    )


def downgrade() -> None:
    """Remove access-control persistence tables."""

    op.drop_index(
        "ix_oidc_transaction_state_hash",
        table_name="oidc_transaction",
    )
    op.drop_table("oidc_transaction")
    op.drop_index("ix_app_session_token_hash", table_name="app_session")
    op.drop_table("app_session")
    op.drop_table("account_password")
    op.drop_table("account_branch_grant")
    op.drop_table("branch")
    op.drop_table("account")
