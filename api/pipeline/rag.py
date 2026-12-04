from pipeline.generation import generate
from pipeline.retrival import retrieve


async def answer(q: str) -> tuple[str, list[dict]]:
    tools = await retrieve(q)
    
    context = "\n\n".join(tool["result"] for tool in tools if tool["result"])
    return await generate(q, context), tools
