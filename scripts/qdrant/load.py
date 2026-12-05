import os
import uuid
from pathlib import Path

import pyarrow.parquet as pq
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

DEFAULT_VECTORS_PATH = (
    Path(__file__).resolve().parent / "../../data/vectors/recipes.parquet"
).resolve()
VECTORS_PATH = Path(
    os.environ.get(
        "VECTORS_PATH",
        DEFAULT_VECTORS_PATH,
    )
)
COLLECTION = "recipes"
BATCH_SIZE = 256


def main():
    if not VECTORS_PATH.is_file():
        raise FileNotFoundError(f"Vector file does not exist: {VECTORS_PATH}")

    url = os.environ.get("QDRANT_URL", "http://localhost:6333")
    frame = pq.read_table(VECTORS_PATH).to_pydict()
    total = len(frame["recipe_iri"])
    if total == 0:
        raise ValueError(f"Vector file has no rows: {VECTORS_PATH}")

    vector_size = len(frame["vector"][0])
    client = QdrantClient(url=url)

    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)

    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
    )

    for start in range(0, total, BATCH_SIZE):
        end = min(start + BATCH_SIZE, total)
        points = [
            PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, frame["recipe_iri"][index])),
                vector=frame["vector"][index],
                payload={
                    "recipe_iri": frame["recipe_iri"][index],
                    "recipe_name": frame["recipe_name"][index],
                },
            )
            for index in range(start, end)
        ]
        client.upsert(collection_name=COLLECTION, points=points)
        print(f"Loaded {end:,}/{total:,} vectors", flush=True)

    print(f"Qdrant collection {COLLECTION!r} is ready at {url}")


if __name__ == "__main__":
    main()
