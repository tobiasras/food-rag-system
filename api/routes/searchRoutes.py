from fastapi import APIRouter, Query

from clients.embedder import embed
from clients.qdrant import COLLECTION, client

router = APIRouter(prefix="/search", tags=["search"])

@router.get("")
async def search(
    q: str = Query(min_length=1),
    limit: int = Query(10, ge=1, le=50),
) -> dict:
    """Return the nearest recipe vectors for a validated search query."""
    vector = await embed(q)
    
    found = await client.query_points(
        collection_name=COLLECTION,
        query=vector,
        limit=limit,
    )

    return {
        "q": q,
        "results": [
            {
                "recipe_iri": (point.payload or {}).get("recipe_iri"),
                "recipe_name": (point.payload or {}).get("recipe_name"),
                "score": point.score,
            } 
            for point in found.points
        ],
    }
