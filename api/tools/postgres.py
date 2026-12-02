from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from config import DATABASE_URL
from schema import USERS

pool = AsyncConnectionPool(
    conninfo=DATABASE_URL,
    open=False,
    kwargs={"autocommit": True, "row_factory": dict_row},
)


async def open() -> None:
    await pool.open()
    async with pool.connection() as conn:
        await conn.execute(USERS)


async def close() -> None:
    await pool.close()
