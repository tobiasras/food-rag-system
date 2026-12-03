import os

import asyncio
import httpx
import psycopg
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from config import DATABASE_URL, FUSEKI_URL, QDRANT_URL

router = APIRouter(prefix="/health", tags=["health"])


async def _check_http(client: httpx.AsyncClient, url: str) -> dict[str, object]:
    try:
        response = await client.get(url)
        response.raise_for_status()
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True}



async def _check_postgres() -> dict[str, object]:
    try:
        async with await psycopg.AsyncConnection.connect(
            DATABASE_URL, connect_timeout=3
        ) as conn:
            await conn.execute("SELECT 1")
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True}



@router.get("")
async def health() -> JSONResponse:
    async with httpx.AsyncClient(timeout=3.0) as client:
        postgres, qdrant, fuseki = await asyncio.gather(
            _check_postgres(),
            _check_http(client, f"{QDRANT_URL}/readyz"),
            _check_http(client, f"{FUSEKI_URL}/$/ping"),
        )
    checks = {"postgres": postgres, "qdrant": qdrant, "fuseki": fuseki}
    ok = all(check["ok"] for check in checks.values())

    return JSONResponse(
        status_code=200 if ok else 503,
        content={"status": "oki" if ok else "degraded", "checks": checks},
    )