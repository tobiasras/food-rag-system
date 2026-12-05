import time

from clients.embedder import embed
from clients.qdrant import COLLECTION, client as vector_search_client
from repository.GraphRepo import resolveIRI


def _ms(start: float) -> float:
    """Return elapsed milliseconds since a performance-counter timestamp."""
    return round((time.perf_counter() - start) * 1000, 1)

SEARCH_RECIPES_TOOL = {
    "type": "function",
    "function": {
        "name": "search_recipes",
        "description": (
            "Search the recipe collection by dish name or description. "
            "Returns matching recipes with ingredients and diet labels. "
            "Use this only when the question needs recipes from the collection."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Dish name or short description to search for.",
                },
                "limit": {
                    "type": "integer",
                    "description": "How many recipes will be included in search"
                }
            },
            "required": ["q"],
        },
    },
}


async def search_recipes(q: str, limit=15) -> dict:
    """Find semantically similar recipes and resolve their graph details."""
    embed_started = time.perf_counter()
    vector = await embed(q)
    embed_ms = _ms(embed_started)

    search_started = time.perf_counter()
    found = await vector_search_client.query_points(
        collection_name=COLLECTION,
        query=vector,
        limit=limit,
    )
    search_ms = _ms(search_started)

    resolve_started = time.perf_counter()
    blocks: list[str] = []

    for point in found.points:
        iri = (point.payload or {}).get("recipe_iri")

        if not iri:
            continue

        recipe = await resolveIRI(iri)

        if recipe is None:
            continue

        blocks.append(f"Score: {point.score}\n{recipe.to_context()}")

    resolve_ms = _ms(resolve_started)
    return {
        "result": "\n\n".join(blocks),
        "query": None,
        "steps": [
            {"name": "embed", "duration_ms": embed_ms},
            {"name": "vector_search", "duration_ms": search_ms},
            {"name": "resolve", "duration_ms": resolve_ms},
        ],
    }
