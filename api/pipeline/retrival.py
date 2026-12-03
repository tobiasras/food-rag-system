
import json

from pydoc import resolve
from tools.fusiki import client as knowledge_graph_client
from tools.qdrant import COLLECTION, client as vector_search_client
from tools.embedder import embed
from tools.llm import complete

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
                }
            },
            "required": ["q"],
        },
    },
}



async def retrieve(q: str) -> str:
    """Let the model search recipes when the question needs them."""
    
    response = await complete(
        [
            {
                "role": "system",
                "content": (
                    "Decide if this question needs a recipe lookup. "
                    "Call search_recipes when it does. "
                    "If it does not, do not call a tool."
                ),
            },
            {"role": "user", "content": q},
        ],
        [SEARCH_RECIPES_TOOL],
    )

    message = response.choices[0].message # reply 
    
    if not message.tool_calls:
        return ""

    blocks = [
        await _run_search(call.function.name, call.function.arguments, q)
        for call in message.tool_calls
    ]

    return "\n\n".join(block for block in blocks if block)




async def _search_recipes(q: str) -> str:
    vector = await embed(q)

    found = await vector_search_client.query_points(
        collection_name=COLLECTION,
        query=vector,
        limit=5,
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




async def _run_search(name: str, arguments: str, question: str) -> str:
    if name != "search_recipes":
        return ""
    try:
        payload = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        return ""
    query = payload.get("q") or question
    return await _search_recipes(query)









async def _query_recipes():

    ...
