import json

from clients.llm import complete

from tools.query_recipes import QUERY_RECIPES_TOOL, query_recipes
from tools.search_recipes import SEARCH_RECIPES_TOOL, search_recipes


async def retrieve(q: str) -> list[dict]:
    """Let the model search recipes when the question needs them."""

    response = await complete(
        [
            {
                "role": "system",
                "content": (
                    "Decide how to look up recipes. "
                    "Call search_recipes for a dish name or a loose description. "
                    "Call query_recipes when the question states ingredients, a cuisine, "
                    "a meal or dish type, a diet, a caution, or a calorie limit. "
                    "Call both when the question needs a dish and a hard constraint. "
                    "If the question needs no recipes, do not call a tool."
                    "Assume that the user wants a main-course unless specified"
                ),
            },
            {"role": "user", "content": q},
        ],
        [SEARCH_RECIPES_TOOL, QUERY_RECIPES_TOOL],
    )

    message = response.choices[0].message

    if not message.tool_calls:
        return []

    return [
        await _run_tool(call.function.name, call.function.arguments, q)
        for call in message.tool_calls
    ]


async def _run_tool(name: str, arguments: str, question: str) -> dict:
    try:
        payload = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        return {"name": name, "arguments": arguments, "result": ""}

    if not isinstance(payload, dict):
        return {"name": name, "arguments": payload, "result": ""}

    if name == "search_recipes":
        query = payload.get("q") or question
        limit = payload.get("limit") or 5
        arguments_used = {"q": query, "limit": limit}
        result = await search_recipes(query, limit)
    elif name == "query_recipes":
        arguments_used = payload
        result = await query_recipes(payload)
    else:
        arguments_used = payload
        result = ""

    return {"name": name, "arguments": arguments_used, "result": result}
