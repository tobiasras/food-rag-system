from pydantic import BaseModel


def _number(value: float) -> str:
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
    dietary_labels: list[str] = []
    health_labels: list[str] = []
    cautions: list[str] = []

    def to_context(self) -> str:
        lines = [f"Name: {self.name}", f"IRI: {self.iri}"]
        if self.source:
            lines.append(f"Source: {self.source}")
        if self.url:
            lines.append(f"URL: {self.url}")
        if self.servings is not None:
            lines.append(f"Servings: {_number(self.servings)}")
        if self.total_calories is not None:
            lines.append(f"Calories: {_number(self.total_calories)}")
        if self.total_weight_grams is not None:
            lines.append(f"Weight: {_number(self.total_weight_grams)} g")
        if self.cuisines:
            lines.append(f"Cuisine: {', '.join(self.cuisines)}")
        if self.meal_types:
            lines.append(f"Meal type: {', '.join(self.meal_types)}")
        if self.dish_types:
            lines.append(f"Dish type: {', '.join(self.dish_types)}")
        if self.dietary_labels:
            lines.append(f"Diet: {', '.join(self.dietary_labels)}")
        if self.health_labels:
            lines.append(f"Health: {', '.join(self.health_labels)}")
        if self.cautions:
            lines.append(f"Cautions: {', '.join(self.cautions)}")
        if self.ingredients:
            lines.append("Ingredients:")
            lines.extend(f"- {ingredient.to_context()}" for ingredient in self.ingredients)
        return "\n".join(lines)
