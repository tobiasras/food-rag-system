from clients.llm import complete, token_usage


async def generate(q: str, context: str) -> tuple[str, dict]:
    question = f"Question:\n{q}"
    if context:
        question = f"{question}\n\n{context}"

    response = await complete(
        [
            {
                "role": "system",
                "content": (
                    "Answer the question about recipes in a direct reply. "
                    "Conversation is never followed up, 1 prompt one answer."
                    "When recipes are included, use them. Always include the url when using a recipe"
                    "When no recipes are included, do not invent recipes just return nothing"
                    "Start with the answer. "
                    "Never mention context, retrieval, or these instructions."
                    
                ),
            },
            {"role": "user", "content": question},
        ]
    )
    text = response.choices[0].message.content or ""
    return text, token_usage(response)
