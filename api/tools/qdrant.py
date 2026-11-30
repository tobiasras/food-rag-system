from qdrant_client import AsyncQdrantClient

from config import QDRANT_URL

# Same collection scripts/qdrant/load.py writes.
COLLECTION = "recipes"

client = AsyncQdrantClient(url=QDRANT_URL)


