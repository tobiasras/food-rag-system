from contextlib import asynccontextmanager

from config import EMBEDDING_MODEL_NAME

from routes.health import router as health_router
from routes.search import router as search_router
from routes.users import router as users_router

from tools.llm import close as close_llm
from tools.embedder import embed
from tools.fusiki import close as close_fuseki
from tools.postgres import close as close_postgres
from tools.postgres import open as open_postgres
from tools.qdrant import client as qdrant_client

from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    await open_postgres()
    yield
    await close_postgres()
    await qdrant_client.close()
    await close_fuseki()
    await close_llm()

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
app.include_router(users_router)
