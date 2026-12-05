import asyncio
import time

from clients.fusiki import PREFIXES, query, rows
from repository.GraphRepo import resolveIRI


def _ms(start: float) -> float:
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


def _literal(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )
    return f'"{escaped}"'


def _strings(payload: dict, name: str) -> list[str]:
    value = payload.get(name)
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _recipes_sparql(payload: dict) -> str | None:
    clauses = [
        "  ?recipe a recipe:Recipe .",
        "  ?recipe schema:name ?name .",
    ]
    index = 0
    constrained = False

    for food in _strings(payload, "ingredients"):
        clauses.append(
            f"""  ?recipe recipe:ingredientUsage ?usage{index} .
  ?usage{index} recipe:ingredient ?ingredient{index} .
  ?ingredient{index} rdfs:label ?food{index} .
  FILTER(CONTAINS(LCASE(STR(?food{index})), {_literal(food.casefold())}))"""
        )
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
            constrained = True

    if not constrained:
        return None

    body = "\n".join(clauses)
    return f"""{PREFIXES}
SELECT DISTINCT ?recipe ?name
WHERE {{
{body}
}}
ORDER BY ?name
LIMIT 15
"""


async def query_recipes(payload: dict) -> dict:
    sparql = _recipes_sparql(payload)
    if sparql is None:
        return {"result": "", "query": None, "steps": []}

    query_started = time.perf_counter()
    raw = await query(sparql)
    query_ms = _ms(query_started)

    iris: list[str] = []
    for row in rows(raw):
        iri = row.get("recipe")
        if iri and iri not in iris:
            iris.append(iri)

    resolve_started = time.perf_counter()
    recipes = await asyncio.gather(*(resolveIRI(iri) for iri in iris))
    resolve_ms = _ms(resolve_started)
    
    result = "\n\n".join(recipe.to_context() for recipe in recipes if recipe is not None)

    return {
        "result": result,
        "query": sparql,
        "steps": [
            {"name": "sparql", "duration_ms": query_ms},
            {"name": "resolve", "duration_ms": resolve_ms},
        ],
    }
