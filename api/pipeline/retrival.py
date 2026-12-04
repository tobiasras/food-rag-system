import json
import time

from clients.llm import complete

from tools.query_recipes import QUERY_RECIPES_TOOL, query_recipes
from tools.search_recipes import SEARCH_RECIPES_TOOL, search_recipes


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)


async def retrieve(q: str) -> tuple[list[dict], dict]:
    """Let the model search recipes when the question needs them."""

    started = time.perf_counter()
    selection_started = time.perf_counter()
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
    tool_selection_ms = _ms(selection_started)

    message = response.choices[0].message
    tools = []
    if message.tool_calls:
        tools = [
            await _run_tool(call.function.name, call.function.arguments, q)
            for call in message.tool_calls
        ]

    return tools, {
        "tool_selection_ms": tool_selection_ms,
        "duration_ms": _ms(started),
    }


def _tool_record(name: str, arguments, output: dict, started: float) -> dict:
    return {
        "name": name,
        "arguments": arguments,
        "result": output.get("result") or "",
        "duration_ms": _ms(started),
        "query": output.get("query"),
        "steps": output.get("steps") or [],
    }


async def _run_tool(name: str, arguments: str, question: str) -> dict:
    started = time.perf_counter()
    empty = {"result": "", "query": None, "steps": []}

    try:
        payload = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        return _tool_record(name, arguments, empty, started)

    if not isinstance(payload, dict):
        return _tool_record(name, payload, empty, started)

    if name == "search_recipes":
        query = payload.get("q") or question
        limit = payload.get("limit") or 5
        arguments_used = {"q": query, "limit": limit}
        output = await search_recipes(query, limit)
    elif name == "query_recipes":
        arguments_used = payload
        output = await query_recipes(payload)
    else:
        arguments_used = payload
        output = empty

    return _tool_record(name, arguments_used, output, started)
