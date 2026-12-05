import json
import time

from clients.llm import complete

from tools.query_recipes import QUERY_RECIPES_TOOL, query_recipes
from tools.search_recipes import SEARCH_RECIPES_TOOL, search_recipes

def _ms(start: float) -> float:
    """Return elapsed milliseconds since a performance-counter timestamp."""
    return round((time.perf_counter() - start) * 1000, 1)

_TOOLS = [SEARCH_RECIPES_TOOL, QUERY_RECIPES_TOOL]

async def retrieve(q: str) -> tuple[list[dict], dict]:
    """Select retrieval tools, execute them, and condense useful context."""
    started = time.perf_counter()

    messages: list = [
        {
            "role": "system",
            "content": (
                "Decide how to look up recipes. "
                "Call search_recipes for a dish name or a loose description. "
                "Call query_recipes when the question states ingredients, a cuisine, "
                "a meal or dish type, a diet, a caution, or a calorie limit. "
                "Call both when the question names a dish and also states a hard constraint. "
                "If the question needs no recipes, do not call a tool. "
                "Assume a main course unless the question names another meal type. "
                "On the second look, judge the first results "
                "and call a tool only to fill a gap they left. Do not repeat the same query."
            ),
        },
        {"role": "user", "content": q},
    ]

    tools = []
    passes = []

    selection_started = time.perf_counter()
    response = await complete(messages, _TOOLS, max_tokens=1024)
    selection_ms = _ms(selection_started)
    passes.append({"pass": 1, "selection_ms": selection_ms})

    message = response.choices[0].message
    if message.tool_calls:
        for call in message.tool_calls:
            record = await _run_tool(call.function.name, call.function.arguments, q)
            record["pass"] = 1
            tools.append(record)

    retrieved = "\n\n".join(tool["result"] for tool in tools if tool["result"])
    context = retrieved

    if retrieved:
        condense_started = time.perf_counter()
        chosen = await _condense(q, retrieved)
        passes.append(
            {
                "pass": 2,
                "selection_ms": _ms(condense_started),
                "condensed": chosen if chosen is not None else "Not enough information.",
            }
        )
        context = chosen or ""

    return tools, {
        "tool_selection_ms": selection_ms,
        "duration_ms": _ms(started),
        "passes": passes,
        "context": context,
    }


_NOT_ENOUGH = "not enough information"

_CONDENSE = (
    "Judge whether the retrieved text is good enough to answer the question. "
    "Do not answer the question, and do not add anything that is not in the retrieved text. "
    "If it is good enough and it includes recipes, copy only the best matching recipes in full, "
    "including the URL and every field. Prefer higher scores when scores are shown. "
    "Select 3 recipes unless the question asks for more than 3. "
    "If fewer good recipes were retrieved, copy only those. "
    "If the retrieved text is facts rather than recipes and it answers the question, copy those facts. "
    "If it is not good enough, reply with exactly: Not enough information."
)

def _not_enough(text: str) -> bool:
    """Check whether the model returned the retrieval failure sentinel."""
    return text.strip().casefold().rstrip(".") == _NOT_ENOUGH


async def _condense(question: str, retrieved: str) -> str | None:
    """Select the best retrieved records without introducing new facts."""
    response = await complete(
        [
            {"role": "system", "content": _CONDENSE},
            {
                "role": "user",
                "content": f"Question:\n{question}\n\nRetrieved:\n{retrieved}",
            },
        ]
    )
    text = (response.choices[0].message.content or "").strip()
    if _not_enough(text):
        return None
    return text or retrieved


def _tool_record(name: str, arguments, output: dict, started: float) -> dict:
    """Normalize a tool result and attach its arguments and timing data."""
    return {
        "name": name,
        "arguments": arguments,
        "result": output.get("result") or "",
        "duration_ms": _ms(started),
        "query": output.get("query"),
        "steps": output.get("steps") or [],
    }


async def _run_tool(name: str, arguments: str, question: str) -> dict:
    """Validate a model tool call and dispatch it to the matching retriever."""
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
        limit = payload.get("limit") or 15
        arguments_used = {"q": query, "limit": limit}
        output = await search_recipes(query, limit)

    elif name == "query_recipes":
        arguments_used = payload
        output = await query_recipes(payload)

    else:
        arguments_used = payload
        output = empty

    return _tool_record(name, arguments_used, output, started)
