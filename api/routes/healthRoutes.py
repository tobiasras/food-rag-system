import asyncio

import httpx
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from config import FUSEKI_URL, QDRANT_URL

router = APIRouter(prefix="/health", tags=["health"])


async def _check_http(client: httpx.AsyncClient, url: str) -> dict[str, object]:
    """Call a dependency health URL and normalize success or failure."""
    try:
        response = await client.get(url)
        response.raise_for_status()
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True}


@router.get("")
async def health() -> JSONResponse:
    """Report whether Qdrant and Fuseki are both reachable."""
    async with httpx.AsyncClient(timeout=3.0) as client:
        qdrant, fuseki = await asyncio.gather(
            _check_http(client, f"{QDRANT_URL}/readyz"),
            _check_http(client, f"{FUSEKI_URL}/$/ping"),
        )
    checks = {"qdrant": qdrant, "fuseki": fuseki}
    ok = all(check["ok"] for check in checks.values())

    return JSONResponse(
        status_code=200 if ok else 503,
        content={"status": "oki" if ok else "degraded", "checks": checks},
    )
