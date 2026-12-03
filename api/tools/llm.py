from openai import AsyncOpenAI

from config import CHAT_MODEL_NAME, DTU_CAMPUS_AI_KEY, DTU_CAMPUS_AI_URL


client = AsyncOpenAI(
    api_key=DTU_CAMPUS_AI_KEY,
    base_url=DTU_CAMPUS_AI_URL,
)

async def chat(prompt: str) -> str:
    response = await client.chat.completions.create(
        model=CHAT_MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
    )
    message = response.choices[0].message.content
    return message or ""


async def complete(messages: list, tools: list | None = None):
    """Run one chat completion. Pass tools when the model may call a function."""
    options: dict = {"model": CHAT_MODEL_NAME, "messages": messages}
    if tools:
        options["tools"] = tools
        options["tool_choice"] = "auto"
    return await client.chat.completions.create(**options)
    
async def close() -> None:
    await client.close()