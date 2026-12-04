import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import type { Ingredient, Recipe } from "@/lib/api"

function formatNumber(value: number): string {
  return Number.isInteger(value) ? String(Math.trunc(value)) : String(value)
}

function ingredientLine(ingredient: Ingredient): string {
  if (ingredient.text) {
    return ingredient.text
  }
  const parts: string[] = []
  if (ingredient.quantity != null) {
    parts.push(formatNumber(ingredient.quantity))
  }
  if (ingredient.unit) {
    parts.push(ingredient.unit)
  }
  parts.push(ingredient.name)
  if (ingredient.weight_grams != null) {
    parts.push(`(${formatNumber(ingredient.weight_grams)} g)`)
  }
  return parts.join(" ")
}

function BadgeRow({ labels }: { labels: string[] }) {
  if (labels.length === 0) {
    return null
  }
  return (
    <>
      {labels.map((label) => (
        <Badge key={label} variant="secondary">
          {label}
        </Badge>
      ))}
    </>
  )
}

export function RecipeCard({
  recipe,
  score,
}: {
  recipe: Recipe
  score?: number | null
}) {
  const facts = [
    recipe.source,
    recipe.servings != null ? `${formatNumber(recipe.servings)} servings` : null,
    recipe.total_calories != null
      ? `${formatNumber(recipe.total_calories)} kcal`
      : null,
    recipe.total_weight_grams != null
      ? `${formatNumber(recipe.total_weight_grams)} g`
      : null,
    score != null ? `score ${score.toFixed(3)}` : null,
  ].filter((fact): fact is string => fact != null)

  const labels = [
    ...recipe.cuisines,
    ...recipe.meal_types,
    ...recipe.dish_types,
    ...recipe.dietary_labels,
    ...recipe.health_labels,
  ]

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          {recipe.url ? (
            <a
              href={recipe.url}
              target="_blank"
              rel="noopener noreferrer"
              className="underline decoration-foreground/30 underline-offset-4 hover:decoration-foreground"
            >
              {recipe.name}
            </a>
          ) : (
            recipe.name
          )}
        </CardTitle>
        {facts.length > 0 ? (
          <CardDescription>{facts.join(" · ")}</CardDescription>
        ) : null}
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {labels.length > 0 || recipe.cautions.length > 0 ? (
          <div className="flex flex-wrap gap-1.5">
            <BadgeRow labels={labels} />
            {recipe.cautions.map((caution) => (
              <Badge key={caution} variant="destructive">
                {caution}
              </Badge>
            ))}
          </div>
        ) : null}
        {recipe.ingredients.length > 0 ? (
          <ul className="list-disc space-y-1 pl-5 text-sm">
            {recipe.ingredients.map((ingredient, index) => (
              <li key={`${ingredient.name}-${index}`}>
                {ingredientLine(ingredient)}
              </li>
            ))}
          </ul>
        ) : null}
      </CardContent>
    </Card>
  )
}
