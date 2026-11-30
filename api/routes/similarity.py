from fastapi import APIRouter

router = APIRouter(prefix="/similarity", tags=["similarity"])

@router.get("")
def search(q: str, limit: int = 10) -> dict:
    return {"q": q, "limit": limit}