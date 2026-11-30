import os

EMBEDDING_MODEL_NAME = os.environ.get("EMBEDDING_MODEL_NAME", "")
QDRANT_URL = os.environ.get("QDRANT_URL", "http://qdrant:6333")
FUSEKI_URL = os.environ.get("FUSEKI_URL", "http://fuseki:3030")
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://recipe:recipe@postgres:5432/recipe",
)
