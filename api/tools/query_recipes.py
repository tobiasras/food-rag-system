import asyncio
import time

from clients.fusiki import PREFIXES, query, rows
from repository.GraphRepo import resolveIRI


def _ms(start: float) -> float:
    """Return elapsed milliseconds since a performance-counter timestamp."""
    return round((time.perf_counter() - start) * 1000, 1)

QUERY_RECIPES_TOOL = {
    "type": "function",
    "function": {
        "name": "query_recipes",
        "description": (
            "Query the recipe knowledge graph with structured constraints. "
            "Use this for ingredients, cuisine, meal type, dish type, "
            "diets, cautions, or a calorie limit. "
            "Every supplied filter must match. "
            "max_calories is the total for the whole recipe, not per serving."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ingredients": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Foods the recipe must contain. All of them are required.",
                },
                "exclude_ingredients": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Foods the recipe must not contain.",
                },
                "cuisines": {"type": "array", "items": {"type": "string"}},
                "meal_types": {"type": "array", "items": {"type": "string"}},
                "dish_types": {"type": "array", "items": {"type": "string"}},
                "diets": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Diets the recipe must have, such as vegan or low-carb. All of them are required.",
                },
                "exclude_cautions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Cautions the recipe must not have, such as gluten or peanuts.",
                },
                "max_calories": {
                    "type": "number",
                    "description": "Maximum total calories for the whole recipe.",
                },
            },
        },
    },
}


LABEL_FILTERS = [
    ("cuisines", "recipe:hasCuisine", False),
    ("meal_types", "recipe:hasMealType", False),
    ("dish_types", "recipe:hasDishType", False),
    ("diets", "recipe:hasDiet", False),
    ("exclude_cautions", "recipe:hasCaution", True),
]


def _number_literal(value: float) -> str:
    """Format a number as a compact SPARQL numeric literal."""
    if value.is_integer():
        return str(int(value))
    return repr(value)


def _match_bind(variable: str, needle: str, name: str) -> str:
    """Exact label scores 2, a label that starts with the term scores 1, a substring scores 0."""
    literal = _literal(needle.casefold())
    return (
        f"  BIND(IF(LCASE(STR({variable})) = {literal}, 2, "
        f"IF(STRSTARTS(LCASE(STR({variable})), {literal}), 1, 0)) AS {name})"
    )


def _score_text(value: str | None) -> str:
    """Format a SPARQL score for inclusion in retrieved context."""
    if not value:
        return "0"
    try:
        number = float(value)
    except ValueError:
        return value
    if number.is_integer():
        return str(int(number))
    return f"{number:.3f}".rstrip("0").rstrip(".")


def _literal(value: str) -> str:
    """Escape text as a safe quoted SPARQL string literal."""
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )
    return f'"{escaped}"'


def _strings(payload: dict, name: str) -> list[str]:
    """Read one payload field as a cleaned list of non-empty strings."""
    value = payload.get(name)
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _recipes_sparql(payload: dict) -> str | None:
    """Build a ranked recipe query from structured filters."""
    clauses = [
        "  ?recipe a recipe:Recipe .",
        "  ?recipe schema:name ?name .",
    ]
    index = 0
    constrained = False
    match_vars: list[str] = []

    for food in _strings(payload, "ingredients"):
        clauses.append(
            f"""  ?recipe recipe:ingredientUsage ?usage{index} .
  ?usage{index} recipe:ingredient ?ingredient{index} .
  ?ingredient{index} rdfs:label ?food{index} .
  FILTER(CONTAINS(LCASE(STR(?food{index})), {_literal(food.casefold())}))"""
        )
        match_vars.append(f"?match{index}")
        clauses.append(_match_bind(f"?food{index}", food, f"?match{index}"))
        index += 1
        constrained = True

    for food in _strings(payload, "exclude_ingredients"):
        clauses.append(
            f"""  FILTER NOT EXISTS {{
    ?recipe recipe:ingredientUsage ?excludedUsage{index} .
    ?excludedUsage{index} recipe:ingredient ?excludedIngredient{index} .
    ?excludedIngredient{index} rdfs:label ?excludedFood{index} .
    FILTER(CONTAINS(LCASE(STR(?excludedFood{index})), {_literal(food.casefold())}))
  }}"""
        )
        index += 1
        constrained = True

    for key, predicate, exclude in LABEL_FILTERS:
        for label in _strings(payload, key):
            if exclude:
                clauses.append(
                    f"""  FILTER NOT EXISTS {{
    ?recipe {predicate} ?excluded{index} .
    ?excluded{index} rdfs:label ?excludedLabel{index} .
    FILTER(CONTAINS(LCASE(STR(?excludedLabel{index})), {_literal(label.casefold())}))
  }}"""
                )
            else:
                clauses.append(
                    f"""  ?recipe {predicate} ?node{index} .
  ?node{index} rdfs:label ?label{index} .
  FILTER(CONTAINS(LCASE(STR(?label{index})), {_literal(label.casefold())}))"""
                )
                match_vars.append(f"?match{index}")
                clauses.append(_match_bind(f"?label{index}", label, f"?match{index}"))
            index += 1
            constrained = True

    max_calories = payload.get("max_calories")
    if max_calories is not None:
        try:
            limit = float(max_calories)
        except (TypeError, ValueError):
            limit = None
        if limit is not None and limit >= 0:
            clauses.append(
                f"  ?recipe recipe:totalCalories ?calories .\n  FILTER(?calories <= {limit})"
            )
            if limit > 0:
                limit_literal = _number_literal(limit)
                match_vars.append(
                    f"(({limit_literal} - ?calories) / {limit_literal})"
                )
            constrained = True

    if not constrained:
        return None

    score_expr = " + ".join(match_vars) if match_vars else "0"
    clauses.append(f"  BIND(({score_expr}) AS ?rowScore)")

    body = "\n".join(clauses)
    return f"""{PREFIXES}
SELECT ?recipe ?name (MAX(?rowScore) AS ?score)
WHERE {{
{body}
}}
GROUP BY ?recipe ?name
ORDER BY DESC(?score) ?name
LIMIT 15
"""


async def query_recipes(payload: dict) -> dict:
    """Query Fuseki for constrained recipes and resolve each result in full."""
    sparql = _recipes_sparql(payload)
    if sparql is None:
        return {"result": "", "query": None, "steps": []}

    query_started = time.perf_counter()
    raw = await query(sparql)
    query_ms = _ms(query_started)

    hits: list[tuple[str, str]] = []
    seen: set[str] = set()
    for row in rows(raw):
        iri = row.get("recipe")
        if not iri or iri in seen:
            continue
        seen.add(iri)
        hits.append((iri, row.get("score") or "0"))

    resolve_started = time.perf_counter()
    recipes = await asyncio.gather(*(resolveIRI(iri) for iri, _score in hits))
    resolve_ms = _ms(resolve_started)

    blocks: list[str] = []
    for recipe, (_iri, score) in zip(recipes, hits):
        if recipe is None:
            continue
        blocks.append(f"Score: {_score_text(score)}\n{recipe.to_context()}")
    result = "\n\n".join(blocks)

    return {
        "result": result,
        "query": sparql,
        "steps": [
            {"name": "sparql", "duration_ms": query_ms},
            {"name": "resolve", "duration_ms": resolve_ms},
        ],
    }
