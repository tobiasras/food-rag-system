from clients.llm import complete


async def generate(q: str, context: str) -> str:
    response = await complete(
        [
            {
                "role": "system",
                "content": (
                    "Answer the question about recipes. "
                    "When context is provided, use it. "
                    "When context is empty, answer without retrieved recipes."
                ),
            },
            {
                "role": "user",
                "content": f"Question:\n{q}\n\nContext:\n{context or 'None'}",
            },
        ]
    )
    return response.choices[0].message.content or ""
