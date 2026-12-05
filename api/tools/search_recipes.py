import asyncio
import time

from clients.embedder import embed
from clients.qdrant import COLLECTION, client as vector_search_client
from repository.GraphRepo import resolveIRI

MAX_CONCURRENT_RESOLVES = 5


def _ms(start: float) -> float:
    """Return elapsed milliseconds since a performance-counter timestamp."""
    return round((time.perf_counter() - start) * 1000, 1)


async def _resolve_limited(iri: str, semaphore: asyncio.Semaphore):
    """Resolve one recipe without exceeding the Fuseki concurrency limit."""
    async with semaphore:
        return await resolveIRI(iri)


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
    points = [
        point
        for point in found.points
        if isinstance((point.payload or {}).get("recipe_iri"), str)
    ]

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_RESOLVES)
    
    recipes = await asyncio.gather(
        *(
            _resolve_limited((point.payload or {})["recipe_iri"], semaphore)
            for point in points
        )
    )

    for point, recipe in zip(points, recipes):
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
