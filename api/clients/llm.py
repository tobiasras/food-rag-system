from openai import AsyncOpenAI

from config import CHAT_MODEL_NAME, DTU_CAMPUS_AI_KEY, DTU_CAMPUS_AI_URL


client = AsyncOpenAI(
    api_key=DTU_CAMPUS_AI_KEY,
    base_url=DTU_CAMPUS_AI_URL,
)

async def chat(prompt: str) -> str:
    """Send a plain user prompt and return the assistant text."""
    response = await client.chat.completions.create(
        model=CHAT_MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
    )
    message = response.choices[0].message.content
    return message or ""


async def complete(messages: list, tools: list | None = None, max_tokens: int | None = None):
    """Run one chat completion. Pass tools when the model may call a function.

    CampusAI writes up to 32768 tokens when max_tokens is omitted. A reply that
    asks for more than that waits behind interactive traffic. The chat role is
    the same model as chat:think with reasoning off, which is the low-latency
    setting.
    """
    options: dict = {"model": CHAT_MODEL_NAME, "messages": messages}
    if CHAT_MODEL_NAME == "chat":
        options["reasoning_effort"] = "none"
    if max_tokens is not None:
        options["max_tokens"] = max_tokens
    if tools:
        options["tools"] = tools
        options["tool_choice"] = "auto"
    return await client.chat.completions.create(**options)


def _count(value) -> int | None:
    """Convert a numeric API metadata value to an integer token count."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return None


def token_usage(response) -> dict:
    """Extract prompt and completion token counts from a model response."""
    usage = getattr(response, "usage", None)
    return {
        "prompt_tokens": _count(getattr(usage, "prompt_tokens", None)),
        "completion_tokens": _count(getattr(usage, "completion_tokens", None)),
    }


_limits: dict | None = None


async def context_limits() -> dict:
    """Max context numbers for the configured chat model. Cached after a successful lookup."""
    global _limits
    if _limits is not None:
        return _limits

    empty = {
        "context_length": None,
        "max_input_tokens": None,
        "max_output_tokens": None,
    }
    try:
        models = await client.models.list()
    except Exception:
        return empty

    for model in models.data:
        if model.id != CHAT_MODEL_NAME:
            continue
        dumped = model.model_dump()
        _limits = {
            "context_length": _count(dumped.get("context_length")),
            "max_input_tokens": _count(dumped.get("max_input_tokens")),
            "max_output_tokens": _count(dumped.get("max_output_tokens")),
        }
        return _limits

    _limits = empty
    return _limits
    
async def close() -> None:
    """Close the shared asynchronous LLM client."""
    await client.close()