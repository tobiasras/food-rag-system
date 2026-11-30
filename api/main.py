from contextlib import asynccontextmanager

from config import EMBEDDING_MODEL_NAME

from routes.health import router as health_router
from routes.search import router as search_router

from tools.embedder import embed
from tools.qdrant import client as qdrant_client

from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await qdrant_client.close()


app = FastAPI(title="Recipe RAG", version="0.1.0", lifespan=lifespan)

@app.get("/")
def root() -> dict[str, str]:
    return {"service": "recipe-rag", "status": "ok", "embed_model": EMBEDDING_MODEL_NAME}


@app.get("/test")
async def test(text):
    vector = await embed(text)    
    return {"text": text, "size": len(vector), "vector": vector}


app.include_router(health_router)
app.include_router(search_router)
