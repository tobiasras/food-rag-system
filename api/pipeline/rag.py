from pipeline.generation import generate
from pipeline.retrival import retrieve


async def answer(q: str) -> str:
    context = await retrieve(q)
    return await generate(q, context)
