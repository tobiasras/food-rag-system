import os

EMBEDDING_MODEL_NAME = os.environ.get("EMBEDDING_MODEL_NAME", "")

QDRANT_URL = os.environ.get("QDRANT_URL", "http://qdrant:6333")
FUSEKI_URL = os.environ.get("FUSEKI_URL", "http://fuseki:3030")
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://recipe:recipe@postgres:5432/recipe",)

DTU_CAMPUS_AI_KEY = os.environ.get("DTU_CAMPUS_AI_KEY", "")
DTU_CAMPUS_AI_URL = os.environ.get("DTU_CAMPUS_AI_URL", "https://api.campusai.compute.dtu.dk/v1",)
CHAT_MODEL_NAME = os.environ.get("CHAT_MODEL_NAME", "")



