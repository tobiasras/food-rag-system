

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from pipeline.rag import answer

router = APIRouter(prefix="/ask", tags=["ask"])

@router.get("")
async def ask(
    q: str = Query(min_length=1),
) -> dict:
    """Answer a question with retrieved recipes and return debug metadata."""
    result, tools, trace = await answer(q)

    return {
        "q": q,
        "tools": tools,
        "results": result,
        "trace": trace,
    }
