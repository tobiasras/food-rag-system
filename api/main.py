from contextlib import asynccontextmanager

from config import EMBEDDING_MODEL_NAME, CHAT_MODEL_NAME

from routes.healthRoutes import router as healthRoutes
from routes.searchRoutes import router as searchRoutes
from routes.usersRoutes import router as usersRoutes
from routes.askRoutes import router as askRoutes
from routes.graphRoutes import router as graphRoutes
from routes.evalRoutes import router as evalRoutes

from clients.llm import close as close_llm
from clients.embedder import embed
from clients.fusiki import close as close_fuseki
from clients.postgres import close as close_postgres
from clients.postgres import open as open_postgres
from clients.qdrant import client as qdrant_client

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
    return {
        "service": "recipe-rag", 
        "status": "ok", 
        "embed_model": EMBEDDING_MODEL_NAME,
        "llm_model":  CHAT_MODEL_NAME
        }
    

@app.get("/test")
async def test(text):
    vector = await embed(text)    
    return {"text": text, "size": len(vector), "vector": vector}


app.include_router(healthRoutes)
app.include_router(searchRoutes)
app.include_router(usersRoutes)
app.include_router(askRoutes)
app.include_router(graphRoutes)
app.include_router(evalRoutes)
