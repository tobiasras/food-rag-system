
from routes.health import router as health_router
from routes.similarity import router as similarity_router

from fastapi import FastAPI

app = FastAPI(title="Recipe RAG", version="0.1.0")

@app.get("/")
def root() -> dict[str, str]:
    return {"service": "recipe-rag", "status": "ok"}


app.include_router(health_router)
app.include_router(similarity_router)
