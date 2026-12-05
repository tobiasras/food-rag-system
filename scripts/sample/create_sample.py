"""Create a small, representative graph/vector pair for demonstrations."""

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.knowledge_graph.create_knowledge_graph import (
    load_recipes,
    recipe_graph,
)

VECTORS_PATH = PROJECT_ROOT / "data" / "vectors" / "recipes.parquet"
CASES_PATH = PROJECT_ROOT / "api" / "eval" / "retrieval_cases.json"
OUTPUT_DIR = PROJECT_ROOT / "data" / "sample"
SAMPLE_SIZE = 250
SEED = 20261205
COVERAGE_COLUMNS = ("cuisine_type", "meal_type", "dish_type", "diet_labels")


def _labels(value) -> list[str]:
    if not isinstance(value, list):
        return []
    return sorted(
        {
            str(item).strip().casefold()
            for item in value
            if str(item).strip()
        }
    )


def _expected_names() -> set[str]:
    cases = json.loads(CASES_PATH.read_text())
    return {
        str(name).strip().casefold()
        for case in cases
        for name in case.get("names") or []
        if str(name).strip()
    }


def _select_indices(recipes, available_iris: set[str]) -> list[int]:
    eligible = [
        index
        for index, row in recipes.iterrows()
        if row["recipe_iri"] in available_iris
    ]
    if len(eligible) < SAMPLE_SIZE:
        raise ValueError(
            f"Only {len(eligible)} recipes have vectors; need {SAMPLE_SIZE}"
        )

    selected: list[int] = []
    selected_set: set[int] = set()

    def add(index: int) -> None:
        if index not in selected_set and len(selected) < SAMPLE_SIZE:
            selected.append(index)
            selected_set.add(index)

    expected_names = _expected_names()
    for index in eligible:
        if str(recipes.at[index, "recipe_name"]).strip().casefold() in expected_names:
            add(index)

    rng = random.Random(SEED)
    shuffled = eligible.copy()
    rng.shuffle(shuffled)

    buckets: dict[tuple[str, str], list[int]] = defaultdict(list)
    for index in shuffled:
        for column in COVERAGE_COLUMNS:
            for label in _labels(recipes.at[index, column]):
                buckets[(column, label)].append(index)

    active = sorted(buckets)
    while active and len(selected) < SAMPLE_SIZE:
        remaining: list[tuple[str, str]] = []
        for key in active:
            bucket = buckets[key]
            while bucket and bucket[-1] in selected_set:
                bucket.pop()
            if bucket:
                add(bucket.pop())
            if bucket:
                remaining.append(key)
            if len(selected) == SAMPLE_SIZE:
                break
        active = remaining

    for index in shuffled:
        add(index)
        if len(selected) == SAMPLE_SIZE:
            break

    return selected


def main() -> None:
    if not VECTORS_PATH.is_file():
        raise FileNotFoundError(f"Vector file does not exist: {VECTORS_PATH}")

    recipes = load_recipes()
    vectors = pq.read_table(VECTORS_PATH)
    vector_iris = vectors.column("recipe_iri").to_pylist()
    vector_index = {iri: index for index, iri in enumerate(vector_iris)}

    indices = _select_indices(recipes, set(vector_index))
    records = recipes.loc[indices].to_dict(orient="records")
    selected_iris = [record["recipe_iri"] for record in records]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    graph_path = OUTPUT_DIR / "recipes.nt"
    graph = recipe_graph(records)
    graph.serialize(destination=graph_path, format="nt", encoding="utf-8")

    vector_rows = pa.array([vector_index[iri] for iri in selected_iris])
    sample_vectors = vectors.take(vector_rows)
    vector_path = OUTPUT_DIR / "recipes.parquet"
    pq.write_table(sample_vectors, vector_path, compression="zstd")

    print(f"Wrote {len(records)} recipes and {len(graph):,} triples to {graph_path}")
    print(f"Wrote {sample_vectors.num_rows} vectors to {vector_path}")


if __name__ == "__main__":
    main()
