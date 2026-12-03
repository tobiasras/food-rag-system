import hashlib
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import quote

import pandas as pd
from pyshacl import validate
from rdflib import RDF, RDFS, XSD, Graph, Literal, Namespace, URIRef

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = PROJECT_ROOT / "data" / "recipes.csv"
ONTOLOGY_PATH = PROJECT_ROOT / "data" / "ontology" / "recipe.ttl"
SHAPES_PATH = PROJECT_ROOT / "data" / "ontology" / "recipe-shapes.ttl"
OUTPUT_PATH = PROJECT_ROOT / "data" / "knowledge_graph" / "recipes.nt"

BASE_IRI = "https://example.org/recipe/"
RECIPE = Namespace(BASE_IRI)
SCHEMA = Namespace("https://schema.org/")

JSON_COLUMNS = [
    "diet_labels",
    "health_labels",
    "cautions",
    "cuisine_type",
    "meal_type",
    "dish_type",
    "ingredients",
    "total_nutrients",
    "daily_values",
]

BATCH_SIZE = 250
conversion_warnings = []


def parse_json(value):
    if pd.isna(value):
        return None
    if isinstance(value, str):
        return json.loads(value)
    return value


def normalized_key(value):
    """Create a stable key so equivalent labels reuse the same IRI."""
    value = str(value).strip().casefold()
    return re.sub(r"\s+", " ", value)


def entity_iri(entity_type, value):
    """Create an IRI for a shared entity such as an ingredient or cuisine."""
    key = normalized_key(value)
    if not key:
        raise ValueError(f"Cannot create a {entity_type} IRI from an empty value")
    return f"{BASE_IRI}{entity_type}/{quote(key, safe='-._~')}"


def hashed_iri(entity_type, *identity_parts):
    """Create an opaque, deterministic IRI for recipe-specific resources."""
    identity = "\x1f".join(normalized_key(part) for part in identity_parts)
    identifier = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
    return f"{BASE_IRI}{entity_type}/{identifier}"


def recipe_iri(row):
    url = row.get("url")
    if isinstance(url, str) and url.strip():
        return hashed_iri("recipe", url)
    return hashed_iri("recipe", row.get("source", ""), row["recipe_name"])


def ingredient_usage_iri(recipe_identifier, position):
    return hashed_iri("ingredient-usage", recipe_identifier, position)


def nutrient_amount_iri(recipe_identifier, nutrient_code):
    return hashed_iri("nutrient-amount", recipe_identifier, nutrient_code)


def is_present(value):
    if value is None or (isinstance(value, str) and not value.strip()):
        return False
    try:
        return not bool(pd.isna(value))
    except (TypeError, ValueError):
        return True


def string_literal(value):
    return Literal(str(value), datatype=XSD.string)


def decimal_literal(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as error:
        raise ValueError(f"Invalid decimal value: {value!r}") from error
    if not number.is_finite():
        raise ValueError(f"Decimal must be finite: {value!r}")
    return Literal(number, datatype=XSD.decimal)


def add_optional_decimal(graph, subject, predicate, value):
    if is_present(value):
        graph.add((subject, predicate, decimal_literal(value)))


def add_classifications(graph, recipe_node, row):
    mappings = [
        ("cuisine_type", RECIPE.hasCuisine, RECIPE.Cuisine, "cuisine"),
        ("meal_type", RECIPE.hasMealType, RECIPE.MealType, "meal-type"),
        ("dish_type", RECIPE.hasDishType, RECIPE.DishType, "dish-type"),
        ("diet_labels", RECIPE.hasDietaryLabel, RECIPE.DietaryLabel, "dietary-label"),
        ("health_labels", RECIPE.hasHealthLabel, RECIPE.HealthLabel, "health-label"),
        ("cautions", RECIPE.hasCaution, RECIPE.Caution, "caution"),
    ]

    for column, predicate, rdf_class, iri_type in mappings:
        for label in row.get(column) or []:
            if not is_present(label):
                continue
            node = URIRef(entity_iri(iri_type, label))
            graph.add((recipe_node, predicate, node))
            graph.add((node, RDF.type, rdf_class))
            graph.add((node, RDFS.label, Literal(str(label), lang="en")))


def add_ingredients(graph, recipe_node, row):
    for position, ingredient_data in enumerate(row.get("ingredients") or []):
        food = ingredient_data.get("food")
        if not is_present(food):
            continue

        usage_node = URIRef(ingredient_usage_iri(str(recipe_node), position))
        ingredient_node = URIRef(entity_iri("ingredient", food))

        graph.add((recipe_node, RECIPE.ingredientUsage, usage_node))
        graph.add((usage_node, RDF.type, RECIPE.IngredientUsage))
        graph.add((usage_node, RECIPE.ingredient, ingredient_node))
        graph.add((ingredient_node, RDF.type, RECIPE.Ingredient))
        graph.add((ingredient_node, RDFS.label, Literal(normalized_key(food), lang="en")))

        add_optional_decimal(graph, usage_node, RECIPE.quantity, ingredient_data.get("quantity"))
        add_optional_decimal(
            graph,
            usage_node,
            RECIPE.ingredientWeightGrams,
            ingredient_data.get("weight"),
        )

        unit = ingredient_data.get("measure")
        if is_present(unit):
            graph.add((usage_node, RECIPE.unit, string_literal(unit)))

        text = ingredient_data.get("text")
        if is_present(text):
            graph.add((usage_node, RECIPE.ingredientText, Literal(str(text), lang="en")))


def add_nutrients(graph, recipe_node, row):
    daily_values = row.get("daily_values") or {}

    for code, nutrient_data in (row.get("total_nutrients") or {}).items():
        amount = nutrient_data.get("quantity")
        if is_present(amount) and Decimal(str(amount)) < 0:
            conversion_warnings.append(
                {
                    "recipe": row["recipe_name"],
                    "nutrient": code,
                    "value": amount,
                    "reason": "Negative nutrient amount omitted",
                }
            )
            continue

        nutrient_node = URIRef(entity_iri("nutrient", code))
        amount_node = URIRef(nutrient_amount_iri(str(recipe_node), code))

        graph.add((recipe_node, RECIPE.nutrientAmount, amount_node))
        graph.add((amount_node, RDF.type, RECIPE.NutrientAmount))
        graph.add((amount_node, RECIPE.nutrient, nutrient_node))
        graph.add((nutrient_node, RDF.type, RECIPE.Nutrient))
        graph.add((nutrient_node, RECIPE.nutrientCode, string_literal(code)))

        label = nutrient_data.get("label")
        if is_present(label):
            graph.add((nutrient_node, RDFS.label, Literal(str(label), lang="en")))

        amount = nutrient_data.get("quantity")
        if is_present(amount):
            graph.add((amount_node, RECIPE.amount, decimal_literal(amount)))

        unit = nutrient_data.get("unit")
        if is_present(unit):
            graph.add((amount_node, RECIPE.nutrientUnit, string_literal(unit)))

        daily_value = daily_values.get(code, {}).get("quantity")
        add_optional_decimal(graph, amount_node, RECIPE.dailyValuePercent, daily_value)


def recipe_graph(records):
    graph = Graph()
    graph.bind("recipe", RECIPE)
    graph.bind("schema", SCHEMA)

    for row in records:
        recipe_node = URIRef(row["recipe_iri"])
        graph.add((recipe_node, RDF.type, RECIPE.Recipe))
        graph.add((recipe_node, SCHEMA.name, string_literal(row["recipe_name"])))

        if is_present(row.get("url")):
            graph.add((recipe_node, SCHEMA.url, URIRef(str(row["url"]))))
        if is_present(row.get("source")):
            graph.add((recipe_node, RECIPE.sourceName, string_literal(row["source"])))

        add_optional_decimal(graph, recipe_node, RECIPE.servings, row.get("servings"))
        add_optional_decimal(graph, recipe_node, RECIPE.totalCalories, row.get("calories"))
        add_optional_decimal(
            graph,
            recipe_node,
            RECIPE.totalWeightGrams,
            row.get("total_weight_g"),
        )

        add_ingredients(graph, recipe_node, row)
        add_nutrients(graph, recipe_node, row)
        add_classifications(graph, recipe_node, row)

    return graph


def load_recipes():
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"Recipe CSV does not exist: {CSV_PATH}")

    recipes = pd.read_csv(CSV_PATH)
    recipes[JSON_COLUMNS] = recipes[JSON_COLUMNS].apply(
        lambda column: column.map(parse_json)
    )
    recipes["recipe_iri"] = recipes.apply(recipe_iri, axis=1)
    return recipes


def write_graph(recipes):
    ontology_graph = Graph().parse(ONTOLOGY_PATH, format="turtle")
    shapes_graph = Graph().parse(SHAPES_PATH, format="turtle")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = OUTPUT_PATH.with_suffix(OUTPUT_PATH.suffix + ".tmp")
    total_triples = 0
    validated_rows = 0

    try:
        with temporary_path.open("wb") as output_file:
            for start in range(0, len(recipes), BATCH_SIZE):
                batch = recipes.iloc[start : start + BATCH_SIZE]
                batch_graph = recipe_graph(batch.to_dict(orient="records"))

                conforms, _, validation_report = validate(
                    data_graph=batch_graph,
                    shacl_graph=shapes_graph,
                    ont_graph=ontology_graph,
                    inference="rdfs",
                    abort_on_first=False,
                    allow_infos=True,
                    allow_warnings=True,
                    advanced=True,
                )
                if not conforms:
                    raise ValueError(
                        f"SHACL validation failed for rows {start}–{start + len(batch) - 1}:\n"
                        f"{validation_report}"
                    )

                serialized = batch_graph.serialize(format="nt", encoding="utf-8")
                output_file.write(serialized)
                if serialized and not serialized.endswith(b"\n"):
                    output_file.write(b"\n")

                total_triples += len(batch_graph)
                validated_rows += len(batch)
                print(f"Validated {validated_rows:,}/{len(recipes):,} recipes", flush=True)

        temporary_path.replace(OUTPUT_PATH)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    print(f"Wrote {total_triples:,} triples to {OUTPUT_PATH}")
    for warning in conversion_warnings:
        print(
            f"Omitted {warning['nutrient']}={warning['value']} "
            f"on {warning['recipe']}: {warning['reason']}"
        )


def main():
    conversion_warnings.clear()
    recipes = load_recipes()
    write_graph(recipes)


if __name__ == "__main__":
    main()
