import hashlib
import json
import re
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from sentence_transformers import SentenceTransformer

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = PROJECT_ROOT / "data" / "recipes.csv"
OUTPUT_PATH = PROJECT_ROOT / "data" / "vectors" / "recipes.parquet"

BASE_IRI = "https://example.org/recipe/"
MODEL_NAME = "BAAI/bge-small-en-v1.5"
BATCH_SIZE = 64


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


def recipe_text(row):
    lines = row["ingredient_lines"] or []
    return row["recipe_name"] + "\n" + "\n".join(lines)


def load_recipes():
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"Recipe CSV does not exist: {CSV_PATH}")

    recipes = pd.read_csv(
        CSV_PATH,
        usecols=["recipe_name", "source", "url", "ingredient_lines"],
    )
    recipes["ingredient_lines"] = recipes["ingredient_lines"].map(parse_json)
    return recipes


def write_vectors(recipes):
    model = SentenceTransformer(MODEL_NAME)
    max_tokens = model.max_seq_length
    vector_size = model.get_sentence_embedding_dimension()

    records = recipes.to_dict(orient="records")
    if not records:
        raise ValueError(f"Recipe CSV has no rows: {CSV_PATH}")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = OUTPUT_PATH.with_suffix(".parquet.tmp")
    schema = pa.schema(
        [
            ("recipe_iri", pa.string()),
            ("recipe_name", pa.string()),
            ("vector", pa.list_(pa.float32())),
        ]
    )

    writer = None
    try:
        for start in range(0, len(records), BATCH_SIZE):
            batch = records[start : start + BATCH_SIZE]
            texts = [recipe_text(row) for row in batch]
            token_rows = model.tokenizer(
                texts,
                add_special_tokens=True,
                padding=False,
                truncation=False,
            )["input_ids"]
            for row, token_ids in zip(batch, token_rows):
                token_count = len(token_ids)
                if token_count > max_tokens:
                    print(
                        f"{row['recipe_name']}: {token_count} tokens, "
                        f"truncated to {max_tokens}"
                    )

            vectors = model.encode(
                texts,
                batch_size=BATCH_SIZE,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            table = pa.Table.from_pydict(
                {
                    "recipe_iri": [recipe_iri(row) for row in batch],
                    "recipe_name": [row["recipe_name"] for row in batch],
                    "vector": vectors.tolist(),
                },
                schema=schema,
            )
            if writer is None:
                writer = pq.ParquetWriter(temporary_path, schema)
            writer.write_table(table)
            done = min(start + BATCH_SIZE, len(records))
            print(f"Embedded {done:,}/{len(records):,} recipes", flush=True)

        writer.close()
        writer = None
        temporary_path.replace(OUTPUT_PATH)
    except Exception:
        if writer is not None:
            writer.close()
        temporary_path.unlink(missing_ok=True)
        raise

    print(f"Wrote {len(records):,} vectors to {OUTPUT_PATH}")
    print(f"Vector size {vector_size}, max tokens {max_tokens}")


def main():
    recipes = load_recipes()
    write_vectors(recipes)


if __name__ == "__main__":
    main()
