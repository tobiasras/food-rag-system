from clients.embedder import embed
from clients.qdrant import COLLECTION, client as vector_search_client
from repository.GraphRepo import resolveIRI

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


async def search_recipes(q: str, limit=5) -> str:
    vector = await embed(q)

    found = await vector_search_client.query_points(
        collection_name=COLLECTION,
        query=vector,
        limit=limit,
    )

    blocks: list[str] = []

    for point in found.points:
        iri = (point.payload or {}).get("recipe_iri")

        if not iri:
            continue

        recipe = await resolveIRI(iri)

        if recipe is None:
            continue

        blocks.append(f"Score: {point.score}\n{recipe.to_context()}")

    return "\n\n".join(blocks)
