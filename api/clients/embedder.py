import asyncio

from config import EMBEDDING_MODEL_NAME
from sentence_transformers import SentenceTransformer

# BGE retrieval models expect this prefix on queries. Recipe passages were
# encoded without it, so only search-time embedding should add it.
QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "
BATCH_SIZE = 64

model = SentenceTransformer(EMBEDDING_MODEL_NAME)
max_tokens = model.max_seq_length
vector_size = model.get_sentence_embedding_dimension()


def _embed_query(text: str) -> list[float]:
    """Encode one search query with the BGE query instruction."""
    vector = model.encode(
        text,
        prompt=QUERY_INSTRUCTION,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return vector.tolist()


def _embed_passages(texts: list[str]) -> list[list[float]]:
    """Encode and normalize recipe passages in batches."""
    vectors = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return vectors.tolist()


async def embed(text: str) -> list[float]:
    """Embed a query in a worker thread to avoid blocking the event loop."""
    return await asyncio.to_thread(_embed_query, text)


async def embed_batch(texts: list[str]) -> list[list[float]]:
    """Embed multiple passages in a worker thread."""
    if not texts:
        return []
    return await asyncio.to_thread(_embed_passages, texts)
