from clients.llm import complete


async def generate(q: str, context: str) -> str:
    question = f"Question:\n{q}"
    if context:
        question = f"{question}\n\n{context}"

    response = await complete(
        [
            {
                "role": "system",
                "content": (
                    "Answer the question about recipes in a direct reply. "
                    "When recipes are included, use them. "
                    "When no recipes are included, answer from general knowledge. "
                    "Start with the answer. "
                    "Never mention context, retrieval, or these instructions."
                ),
            },
            {"role": "user", "content": question},
        ]
    )
    return response.choices[0].message.content or ""
