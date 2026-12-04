import { Button } from "@/components/ui/button"

const CUISINES = [
  "American",
  "Italian",
  "Mediterranean",
  "French",
  "Mexican",
  "Indian",
  "Chinese",
  "Japanese",
  "Greek",
  "Korean",
  "Middle Eastern",
  "Nordic",
]

const HEALTH_LABELS = [
  "Vegetarian",
  "Vegan",
  "Gluten-Free",
  "Dairy-Free",
  "Paleo",
  "Egg-Free",
]

function toggle(selected: string[], label: string): string[] {
  return selected.includes(label)
    ? selected.filter((item) => item !== label)
    : [...selected, label]
}

function OptionGroup({
  title,
  labels,
  selected,
  onToggle,
}: {
  title: string
  labels: string[]
  selected: string[]
  onToggle: (label: string) => void
}) {
  return (
    <div className="flex flex-col gap-1" role="group" aria-label={title}>
      <h3 className="px-2.5 pb-1 text-xs font-medium tracking-wide text-muted-foreground uppercase">
        {title}
      </h3>
      {labels.map((label) => {
        const pressed = selected.includes(label)
        return (
          <Button
            key={label}
            type="button"
            variant={pressed ? "default" : "outline"}
            className="w-full justify-start"
            aria-pressed={pressed}
            onClick={() => onToggle(label)}
          >
            {label}
          </Button>
        )
      })}
    </div>
  )
}

export function Options({
  cuisines,
  healthLabels,
  onCuisinesChange,
  onHealthLabelsChange,
}: {
  cuisines: string[]
  healthLabels: string[]
  onCuisinesChange: (cuisines: string[]) => void
  onHealthLabelsChange: (healthLabels: string[]) => void
}) {
  return (
    <aside className="sticky top-[var(--header-height)] flex h-[calc(100svh-var(--header-height))] w-56 shrink-0 flex-col gap-6 overflow-y-auto border-r bg-white px-3 py-8">
      <h2 className="px-2.5 font-heading text-sm font-semibold tracking-tight">
        Options
      </h2>
      <OptionGroup
        title="Cuisines"
        labels={CUISINES}
        selected={cuisines}
        onToggle={(label) => onCuisinesChange(toggle(cuisines, label))}
      />
      <OptionGroup
        title="Health labels"
        labels={HEALTH_LABELS}
        selected={healthLabels}
        onToggle={(label) => onHealthLabelsChange(toggle(healthLabels, label))}
      />
    </aside>
  )
}
