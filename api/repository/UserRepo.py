import bcrypt

from models.user import User
from clients.postgres import pool


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def to_user(row: dict) -> User:
    return User(id=str(row["id"]), email=row["email"])


async def create(email: str, password: str) -> User:
    async with pool.connection() as conn:
        cur = await conn.execute(
            """
            INSERT INTO users (email, password_hash)
            VALUES (%s, %s)
            RETURNING id, email
            """,
            (email, hash_password(password)),
        )
        row = await cur.fetchone()
    return to_user(row)


async def fetch(user_id: str) -> User | None:
    async with pool.connection() as conn:
        cur = await conn.execute(
            "SELECT id, email FROM users WHERE id = %s",
            (user_id,),
        )
        row = await cur.fetchone()
    return to_user(row) if row else None


async def update(
    user_id: str,
    email: str | None = None,
    password: str | None = None,
) -> User | None:
    sets: list[str] = []
    params: list[str] = []

    if email is not None:
        sets.append("email = %s")
        params.append(email)
    if password is not None:
        sets.append("password_hash = %s")
        params.append(hash_password(password))

    if not sets:
        return await fetch(user_id)

    sets.append("updated_at = now()")
    params.append(user_id)

    async with pool.connection() as conn:
        cur = await conn.execute(
            f"UPDATE users SET {', '.join(sets)} WHERE id = %s RETURNING id, email",
            params,
        )
        row = await cur.fetchone()
        
    return to_user(row) if row else None
