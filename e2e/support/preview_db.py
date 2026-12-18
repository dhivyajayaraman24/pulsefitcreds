import asyncio
import json
import sys

from sqlalchemy import select

from api.config import Settings
from api.db import Account, AccountPassword, Base, create_engine
from api.seed_demo_access import seed_initial_login


async def reset_database() -> dict[str, str]:
    settings = Settings()
    engine = create_engine(settings)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
            await connection.run_sync(Base.metadata.create_all)
    finally:
        await engine.dispose()

    return {"status": "reset"}


async def seed_database() -> dict[str, str]:
    settings = Settings()
    message = await seed_initial_login(settings)
    return {"status": "seeded", "message": message}


async def account_snapshot() -> dict[str, str | None]:
    settings = Settings()
    engine = create_engine(settings)
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                select(
                    Account.id,
                    Account.display_name,
                    Account.normalized_email,
                    Account.role,
                    AccountPassword.password_hash,
                )
                .join(
                    AccountPassword,
                    AccountPassword.account_id == Account.id,
                )
                .where(Account.normalized_email == settings.seed_admin_email)
            )
            row = result.one_or_none()
    finally:
        await engine.dispose()

    if row is None:
        return {"accountId": None}

    return {
        "accountId": row.id,
        "displayName": row.display_name,
        "normalizedEmail": row.normalized_email,
        "role": row.role,
        "passwordHash": row.password_hash,
    }


async def main() -> int:
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "reset":
        result = await reset_database()
    elif command == "seed":
        result = await seed_database()
    elif command == "snapshot":
        result = await account_snapshot()
    else:
        sys.stderr.write("Usage: preview_db.py reset|seed|snapshot\n")
        return 2

    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
