import asyncio

from models.recipe import Ingredient, Recipe
from clients.fusiki import PREFIXES, query, rows

_INVALID_IRI_CHARS = set('<>"{}|^`\\ \n\r\t')

def _iri_ref(iri: str) -> str:
    """Validate an absolute HTTP IRI and format it for SPARQL."""
    if not iri.startswith(("http://", "https://")) or any(
        char in _INVALID_IRI_CHARS for char in iri
    ):
        raise ValueError(f"Invalid IRI: {iri!r}")
    return f"<{iri}>"


def _number(value: str | None) -> float | None:
    """Convert an optional SPARQL numeric value to a float."""
    if value is None:
        return None
    return float(value)


def _first(bindings: list[dict[str, str]], name: str) -> str | None:
    """Return the first available value for a binding name."""
    for binding in bindings:
        if name in binding:
            return binding[name]
    return None


def _labels(bindings: list[dict[str, str]], kind: str) -> list[str]:
    """Collect unique labels of one classification kind in result order."""
    seen: list[str] = []
    for binding in bindings:
        if binding.get("kind") != kind:
            continue
        label = binding.get("label")
        if label and label not in seen:
            seen.append(label)
    return seen


def _ingredients(bindings: list[dict[str, str]]) -> list[Ingredient]:
    """Convert SPARQL bindings into unique ingredient models."""
    ingredients: list[Ingredient] = []
    seen: set[tuple] = set()
    for binding in bindings:
        name = binding.get("food")
        if not name:
            continue
        ingredient = Ingredient(
            name=name,
            text=binding.get("text"),
            quantity=_number(binding.get("quantity")),
            unit=binding.get("unit"),
            weight_grams=_number(binding.get("weight")),
        )
        key = (
            ingredient.name,
            ingredient.text,
            ingredient.quantity,
            ingredient.unit,
            ingredient.weight_grams,
        )
        if key in seen:
            continue
        seen.add(key)
        ingredients.append(ingredient)
    return ingredients


def _recipe_query(iri_ref: str) -> str:
    """Build the SPARQL query for a recipe's scalar metadata."""
    return f"""{PREFIXES}
        SELECT ?name ?url ?source ?servings ?calories ?weight
        WHERE {{
        {iri_ref} schema:name ?name .
        OPTIONAL {{ {iri_ref} schema:url ?url }}
        OPTIONAL {{ {iri_ref} recipe:sourceName ?source }}
        OPTIONAL {{ {iri_ref} recipe:servings ?servings }}
        OPTIONAL {{ {iri_ref} recipe:totalCalories ?calories }}
        OPTIONAL {{ {iri_ref} recipe:totalWeightGrams ?weight }}
        }}
"""


def _ingredient_query(iri_ref: str) -> str:
    """Build the SPARQL query for a recipe's ingredient usages."""
    return f"""{PREFIXES}
        SELECT ?food ?text ?quantity ?unit ?weight
        WHERE {{
        {iri_ref} recipe:ingredientUsage ?usage .
        ?usage recipe:ingredient ?ingredient .
        ?ingredient rdfs:label ?food .
        OPTIONAL {{ ?usage recipe:ingredientText ?text }}
        OPTIONAL {{ ?usage recipe:quantity ?quantity }}
        OPTIONAL {{ ?usage recipe:unit ?unit }}
        OPTIONAL {{ ?usage recipe:ingredientWeightGrams ?weight }}
        }}
"""


def _label_query(iri_ref: str) -> str:
    """Build the SPARQL query for a recipe's classification labels."""
    return f"""{PREFIXES}
SELECT ?kind ?label
WHERE {{
  {{
    {iri_ref} recipe:hasCuisine ?node .
    BIND("cuisine" AS ?kind)
  }} UNION {{
    {iri_ref} recipe:hasMealType ?node .
    BIND("meal_type" AS ?kind)
  }} UNION {{
    {iri_ref} recipe:hasDishType ?node .
    BIND("dish_type" AS ?kind)
  }} UNION {{
    {iri_ref} recipe:hasDiet ?node .
    BIND("diet" AS ?kind)
  }} UNION {{
    {iri_ref} recipe:hasCaution ?node .
    BIND("caution" AS ?kind)
  }}
  ?node rdfs:label ?label .
}}
"""


async def resolveIRI(iri: str) -> Recipe | None:
    """Resolve a recipe IRI into a complete model using parallel queries."""
    iri_ref = _iri_ref(iri)

    recipe_result, ingredient_result, label_result = await asyncio.gather(
        query(_recipe_query(iri_ref)),
        query(_ingredient_query(iri_ref)),
        query(_label_query(iri_ref)),
    )

    recipe_rows = rows(recipe_result)
    
    if not recipe_rows:
        return None

    label_rows = rows(label_result)
        
    return Recipe(
        iri=iri,
        name=_first(recipe_rows, "name") or "",
        url=_first(recipe_rows, "url"),
        source=_first(recipe_rows, "source"),
        servings=_number(_first(recipe_rows, "servings")),
        total_calories=_number(_first(recipe_rows, "calories")),
        total_weight_grams=_number(_first(recipe_rows, "weight")),
        ingredients=_ingredients(rows(ingredient_result)),
        cuisines=_labels(label_rows, "cuisine"),
        meal_types=_labels(label_rows, "meal_type"),
        dish_types=_labels(label_rows, "dish_type"),
        diets=_labels(label_rows, "diet"),
        cautions=_labels(label_rows, "caution"),
        )
