import { useState, type FormEvent } from "react"
import { NBodyLoader } from "@/components/creative/nbody-loader"
import { Container } from "@/components/layout/container"
import { Header } from "@/components/layout/header"
import { MarkdownView } from "@/components/markdown"
import { RecipeCard } from "@/components/recipe-card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { ask, irisFromTools, resolveRecipes, search, type Recipe } from "@/lib/api"

type Result =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "error"; message: string }
  | {
      status: "ready"
      answer?: string
      recipes: Recipe[]
      scores: Map<string, number>
      note: string | null
    }

function QueryForm({
  name,
  placeholder,
  submitLabel,
  pending,
  onSubmit,
}: {
  name: string
  placeholder: string
  submitLabel: string
  pending: boolean
  onSubmit: (query: string) => void
}) {
  const [query, setQuery] = useState("")

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const next = query.trim()
    if (!next || pending) {
      return
    }
    onSubmit(next)
  }

  return (
    <form onSubmit={handleSubmit} className="flex gap-2">
      <Input
        name={name}
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder={placeholder}
        aria-label={placeholder}
      />
      <Button type="submit" disabled={pending || query.trim().length === 0}>
        {pending ? "Working…" : submitLabel}
      </Button>
    </form>
  )
}

function ResultView({ result }: { result: Result }) {
  if (result.status === "idle") {
    return null
  }
  if (result.status === "loading") {
    return (
      <div
        className="flex h-48 w-full items-center justify-center"
        role="status"
        aria-label="Looking up recipes"
      >
        <NBodyLoader />
      </div>
    )
  }
  if (result.status === "error") {
    return <p className="text-sm text-destructive">{result.message}</p>
  }

  return (
    <div className="flex flex-col gap-4">
      {result.answer ? <MarkdownView>{result.answer}</MarkdownView> : null}
      {result.note ? (
        <p className="text-sm text-muted-foreground">{result.note}</p>
      ) : null}
      {result.recipes.map((recipe) => (
        <RecipeCard
          key={recipe.iri}
          recipe={recipe}
          score={result.scores.get(recipe.iri)}
        />
      ))}
    </div>
  )
}

function AskPanel() {
  const [result, setResult] = useState<Result>({ status: "idle" })

  async function onSubmit(query: string) {
    setResult({ status: "loading" })
    try {
      const response = await ask(query)
      const iris = irisFromTools(response.tools ?? [])
      const { recipes, missing } = await resolveRecipes(iris)
      setResult({
        status: "ready",
        answer: response.results,
        recipes,
        scores: new Map(),
        note:
          recipes.length === 0
            ? "No recipes were retrieved."
            : missing.length > 0
              ? "Some matching recipes could not be loaded."
              : null,
      })
    } catch {
      setResult({ status: "error", message: "Ask failed. Try again." })
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <QueryForm
        name="ask"
        placeholder="Ask about a recipe"
        submitLabel="Ask"
        pending={result.status === "loading"}
        onSubmit={onSubmit}
      />
      <ResultView result={result} />
    </div>
  )
}

function SearchPanel() {
  const [result, setResult] = useState<Result>({ status: "idle" })

  async function onSubmit(query: string) {
    setResult({ status: "loading" })
    try {
      const response = await search(query)
      const hits = response.results ?? []
      const iris = hits.flatMap((hit) =>
        hit.recipe_iri ? [hit.recipe_iri] : [],
      )
      const { recipes, missing } = await resolveRecipes(iris)
      const scores = new Map<string, number>()
      for (const hit of hits) {
        if (hit.recipe_iri && hit.score != null) {
          scores.set(hit.recipe_iri, hit.score)
        }
      }
      setResult({
        status: "ready",
        recipes,
        scores,
        note:
          hits.length === 0
            ? "No recipes found."
            : missing.length > 0
              ? "Some matching recipes could not be loaded."
              : null,
      })
    } catch {
      setResult({ status: "error", message: "Search failed. Try again." })
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <QueryForm
        name="search"
        placeholder="Search recipes"
        submitLabel="Search"
        pending={result.status === "loading"}
        onSubmit={onSubmit}
      />
      <ResultView result={result} />
    </div>
  )
}

export default function App() {
  return (
    <>
      <Header />
      <main className="mt-[var(--header-height)] min-h-svh bg-white">
        <Container className="flex flex-col gap-8 py-8 md:py-12">
          <div className="flex flex-col gap-3">
            <h1 className="font-heading text-4xl font-semibold tracking-tight text-foreground md:text-5xl">
              Recipes
            </h1>
            <p className="max-w-lg text-base text-muted-foreground md:text-lg">
              Ask a question or search the collection.
            </p>
          </div>
          <Tabs defaultValue="ask">
            <TabsList>
              <TabsTrigger value="ask">Ask</TabsTrigger>
              <TabsTrigger value="search">Search</TabsTrigger>
            </TabsList>
            <TabsContent value="ask" className="pt-4">
              <AskPanel />
            </TabsContent>
            <TabsContent value="search" className="pt-4">
              <SearchPanel />
            </TabsContent>
          </Tabs>
        </Container>
      </main>
    </>
  )
}
