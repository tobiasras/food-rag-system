import { useEffect, useRef, useState, type FormEvent } from "react"
import { NBodyLoader } from "@/components/creative/nbody-loader"
import { DebugTimeline } from "@/components/debug-timeline"
import { EvalReportsView } from "@/components/eval-reports"
import { Container } from "@/components/layout/container"
import { Header } from "@/components/layout/header"
import { MarkdownView } from "@/components/markdown"
import { RecipeCard } from "@/components/recipe-card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import {
  ask,
  resolveRecipes,
  search,
  type AskTrace,
  type Recipe,
  type ToolCall,
} from "@/lib/api"

type Result =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "error"; message: string }
  | {
      status: "ready"
      question: string
      answer?: string
      recipes: Recipe[]
      scores: Map<string, number>
      tools: ToolCall[]
      trace: AskTrace | null
      note: string | null
    }

function QueryForm({
  name,
  placeholder,
  submitLabel,
  query,
  pending,
  canSubmit,
  onQueryChange,
  onSubmit,
}: {
  name: string
  placeholder: string
  submitLabel: string
  query: string
  pending: boolean
  canSubmit: boolean
  onQueryChange: (query: string) => void
  onSubmit: (query: string) => void
}) {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!canSubmit || pending) {
      return
    }
    onSubmit(query.trim())
  }

  return (
    <form onSubmit={handleSubmit} className="flex gap-2">
      <Input
        name={name}
        value={query}
        onChange={(event) => onQueryChange(event.target.value)}
        placeholder={placeholder}
        aria-label={placeholder}
      />
      <Button type="submit" disabled={pending || !canSubmit}>
        {pending ? "Working…" : submitLabel}
      </Button>
    </form>
  )
}

const EXAMPLE_PROMPTS = [
  "Give me Mexican recipes with chicken",
  "Vegan recipes under 600 calories",
  "Italian recipes that use tomato",
  "What can I make for breakfast with eggs?",
]

const LOADING_TEXT = ["Loading...", "Fetching recipes", "Generating response"]

function LoadingStatus() {
  const [step, setStep] = useState(0)

  useEffect(() => {
    if (step >= LOADING_TEXT.length - 1) {
      return
    }
    const timeout = window.setTimeout(() => {
      setStep((current) => current + 1)
    }, 2500)
    return () => window.clearTimeout(timeout)
  }, [step])

  return (
    <p className="animate-pulse text-center text-sm text-muted-foreground">
      {LOADING_TEXT[step]}
    </p>
  )
}

function ResultBody({ result }: { result: Extract<Result, { status: "ready" }> }) {
  if (!result.answer) {
    return null
  }
  return <MarkdownView>{result.answer}</MarkdownView>
}

function LoadingView() {
  return (
    <div className="flex h-[32rem] w-full flex-col" role="status">
      <div className="min-h-0 flex-1">
        <NBodyLoader />
      </div>
      <LoadingStatus />
    </div>
  )
}

function AskResult({ result }: { result: Result }) {
  if (result.status === "idle") {
    return null
  }
  if (result.status === "loading") {
    return <LoadingView />
  }
  if (result.status === "error") {
    return <p className="text-sm text-destructive">{result.message}</p>
  }

  return (
    <Tabs defaultValue="results">
      <TabsList>
        <TabsTrigger value="results">Results</TabsTrigger>
        <TabsTrigger value="debug">Debug</TabsTrigger>
      </TabsList>
      <TabsContent value="results" className="pt-4">
        <ResultBody result={result} />
      </TabsContent>
      <TabsContent value="debug" className="pt-4">
        <DebugTimeline
          question={result.question}
          answer={result.answer}
          tools={result.tools}
          trace={result.trace}
        />
      </TabsContent>
    </Tabs>
  )
}

function ResultView({ result }: { result: Result }) {
  if (result.status === "idle") {
    return null
  }
  if (result.status === "loading") {
    return <LoadingView />
  }
  if (result.status === "error") {
    return <p className="text-sm text-destructive">{result.message}</p>
  }

  return (
    <div className="flex flex-col gap-4">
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

function AskPanel({
  query,
  result,
  canSubmit,
  onQueryChange,
  onSubmit,
  onExample,
}: {
  query: string
  result: Result
  canSubmit: boolean
  onQueryChange: (query: string) => void
  onSubmit: (query: string) => void
  onExample: (prompt: string) => void
}) {
  const pending = result.status === "loading"

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-3">
        <QueryForm
          name="ask"
          placeholder="Ask about a recipe"
          submitLabel="Ask"
          query={query}
          pending={pending}
          canSubmit={canSubmit}
          onQueryChange={onQueryChange}
          onSubmit={onSubmit}
        />
        <div className="flex flex-wrap gap-2">
          {EXAMPLE_PROMPTS.map((prompt) => (
            <Button
              key={prompt}
              type="button"
              variant="outline"
              size="sm"
              disabled={pending}
              onClick={() => onExample(prompt)}
            >
              {prompt}
            </Button>
          ))}
        </div>
      </div>
      <AskResult result={result} />
    </div>
  )
}

async function runAsk(query: string): Promise<Result> {
  try {
    const response = await ask(query)
    return {
      status: "ready",
      question: response.q,
      answer: response.results,
      recipes: [],
      scores: new Map(),
      tools: response.tools ?? [],
      trace: response.trace ?? null,
      note: null,
    }
  } catch {
    return { status: "error", message: "Ask failed. Try again." }
  }
}

export default function App() {
  const [view, setView] = useState<"ask" | "search" | "evals">("ask")
  const [askQuery, setAskQuery] = useState("")
  const [askResult, setAskResult] = useState<Result>({ status: "idle" })
  const [searchQuery, setSearchQuery] = useState("")
  const [searchResult, setSearchResult] = useState<Result>({ status: "idle" })
  const askRequest = useRef(0)
  const searchRequest = useRef(0)
  const askRequestText = askQuery.trim()
  const searchRequestText = searchQuery.trim()

  async function submitAsk(query: string) {
    if (!query) {
      return
    }
    const request = ++askRequest.current
    setAskResult({ status: "loading" })
    const result = await runAsk(query)
    if (request !== askRequest.current) {
      return
    }
    setAskResult(result)
  }

  async function submitSearch() {
    const query = searchRequestText
    if (!query) {
      return
    }
    const request = ++searchRequest.current
    setView("search")
    setSearchResult({ status: "loading" })
    try {
      const response = await search(query)
      if (request !== searchRequest.current) {
        return
      }
      const hits = response.results ?? []
      const iris = hits.flatMap((hit) =>
        hit.recipe_iri ? [hit.recipe_iri] : [],
      )
      const { recipes, missing } = await resolveRecipes(iris)
      if (request !== searchRequest.current) {
        return
      }
      const scores = new Map<string, number>()
      for (const hit of hits) {
        if (hit.recipe_iri && hit.score != null) {
          scores.set(hit.recipe_iri, hit.score)
        }
      }
      setSearchResult({
        status: "ready",
        question: query,
        recipes,
        scores,
        tools: [],
        trace: null,
        note:
          hits.length === 0
            ? "No recipes found."
            : missing.length > 0
              ? "Some matching recipes could not be loaded."
              : null,
      })
    } catch {
      if (request !== searchRequest.current) {
        return
      }
      setSearchResult({ status: "error", message: "Search failed. Try again." })
    }
  }

  return (
    <>
      <Header onHome={() => setView("ask")}>
        <div className="flex min-w-0 flex-1 items-center justify-end gap-4">
          <Button
            type="button"
            variant={view === "evals" ? "default" : "outline"}
            size="sm"
            onClick={() => setView("evals")}
          >
            Evals
          </Button>
          <form
            onSubmit={(event) => {
              event.preventDefault()
              void submitSearch()
            }}
            className="flex w-full max-w-sm gap-2"
          >
          <Input
            name="search"
            value={searchQuery}
            onChange={(event) => setSearchQuery(event.target.value)}
            placeholder="Search recipes"
            aria-label="Search recipes"
          />
          <Button
            type="submit"
            disabled={
              searchResult.status === "loading" || searchRequestText.length === 0
            }
          >
            {searchResult.status === "loading" ? "Working…" : "Search"}
            </Button>
          </form>
        </div>
      </Header>
      <div className="mt-[var(--header-height)] flex min-h-[calc(100svh-var(--header-height))] bg-white">

        <main className="min-w-0 flex-1">
          <Container className="flex flex-col gap-8 py-8 md:py-12">
            {view === "evals" ? (
              <EvalReportsView />
            ) : view === "ask" ? (
              <>
                <div className="flex flex-col gap-3">
                  <h1 className="font-heading text-4xl font-semibold tracking-tight text-foreground md:text-5xl">
                    Recipes
                  </h1>
                  <p className="max-w-lg text-base text-muted-foreground md:text-lg">
                    Ask a question about the collection.
                  </p>
                </div>
                <AskPanel
                  query={askQuery}
                  result={askResult}
                  canSubmit={askRequestText.length > 0}
                  onQueryChange={setAskQuery}
                  onSubmit={(text) => void submitAsk(text)}
                  onExample={(prompt) => {
                    setAskQuery(prompt)
                    void submitAsk(prompt)
                  }}
                />
              </>
            ) : (
              <ResultView result={searchResult} />
            )}
          </Container>
        </main>
      </div>
    </>
  )
}
