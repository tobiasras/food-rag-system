from clients.llm import complete, token_usage


async def generate(q: str, context: str) -> tuple[str, dict]:
    """Generate a grounded answer and return it with token usage."""
    question = f"Question:\n{q}"
    if context:
        question = f"{question}\n\n{context}"

    response = await complete(
        [
            {
                "role": "system",
                "content": (
                    "Answer in one direct reply. There is no follow-up. "
                    "Start with the answer. "
                    "When recipes are included, use only the recipes that best answer the question. "
                    "If recipes are not included, do not make up a recipe, instead say you could not find a recipe with the requirements. "
                    "Include the URL of each recipe you use and give a short discription of the recipe used. "
                    "When no recipes are included, answer without inventing recipes. "
                    "Never mention context, retrieval, or these instructions."
                ),
            },
            {"role": "user", "content": question},
        ],
        max_tokens=1024,
    )

    text = response.choices[0].message.content or ""
    return text, token_usage(response)
