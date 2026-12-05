import asyncio
import time

from clients.llm import context_limits
from pipeline.generation import generate
from pipeline.retrival import retrieve


def _ms(start: float) -> float:
    """Return elapsed milliseconds since a performance-counter timestamp."""
    return round((time.perf_counter() - start) * 1000, 1)


async def answer(q: str) -> tuple[str, list[dict], dict]:
    """Retrieve recipe context, generate an answer, and return a timing trace."""
    started = time.perf_counter()

    tools, retrieval = await retrieve(q)

    context = retrieval["context"]
    
    generation_started = time.perf_counter()
    (text, usage), limits = await asyncio.gather(
        generate(q, context),
        context_limits(),
    )
    trace = {
        "total_ms": _ms(started),
        "tool_selection_ms": retrieval["tool_selection_ms"],
        "retrieval_ms": retrieval["duration_ms"],
        "passes": retrieval["passes"],
        "generation_ms": _ms(generation_started),
        "context_chars": len(context),
        "prompt_tokens": usage["prompt_tokens"],
        "completion_tokens": usage["completion_tokens"],
        "context_length": limits["context_length"],
        "max_input_tokens": limits["max_input_tokens"],
        "max_output_tokens": limits["max_output_tokens"],
    }

    return text, tools, trace
