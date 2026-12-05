from pydantic import BaseModel


def _number(value: float) -> str:
    """Format a float without a decimal suffix when it is integral."""
    if value.is_integer():
        return str(int(value))
    return str(value)


class Ingredient(BaseModel):
    name: str
    text: str | None = None
    quantity: float | None = None
    unit: str | None = None
    weight_grams: float | None = None

    def to_context(self) -> str:
        """Render this ingredient as compact text for an LLM prompt."""
        if self.text:
            return self.text
        parts: list[str] = []
        if self.quantity is not None:
            parts.append(_number(self.quantity))
        if self.unit:
            parts.append(self.unit)
        parts.append(self.name)
        if self.weight_grams is not None:
            parts.append(f"({_number(self.weight_grams)} g)")
        return " ".join(parts)


class Recipe(BaseModel):
    iri: str
    name: str
    url: str | None = None
    source: str | None = None
    servings: float | None = None
    total_calories: float | None = None
    total_weight_grams: float | None = None
    ingredients: list[Ingredient] = []
    cuisines: list[str] = []
    meal_types: list[str] = []
    dish_types: list[str] = []
    diets: list[str] = []
    cautions: list[str] = []

    def to_context(self) -> str:
        """Render all available recipe fields as retrieval context."""
        lines = [f"Name: {self.name}", f"IRI: {self.iri}"]
        if self.url:
            lines.append(f"Url: {self.url}")
        if self.servings is not None:
            lines.append(f"Servings: {_number(self.servings)}")
        if self.total_calories is not None:
            lines.append(f"Total calories: {_number(self.total_calories)}")
        if self.total_weight_grams is not None:
            lines.append(f"Weight: {_number(self.total_weight_grams)} g")
        if self.cuisines:
            lines.append(f"Cuisine: {', '.join(self.cuisines)}")
        if self.meal_types:
            lines.append(f"Meal type: {', '.join(self.meal_types)}")
        if self.dish_types:
            lines.append(f"Dish type: {', '.join(self.dish_types)}")
        if self.diets:
            lines.append(f"Diet: {', '.join(self.diets)}")
        if self.cautions:
            lines.append(f"Cautions: {', '.join(self.cautions)}")
        if self.ingredients:
            lines.append("Ingredients:")
            lines.extend(f"- {ingredient.to_context()}" for ingredient in self.ingredients)
        return "\n".join(lines)
