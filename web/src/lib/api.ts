export type Ingredient = {
  name: string
  text: string | null
  quantity: number | null
  unit: string | null
  weight_grams: number | null
}

export type Recipe = {
  iri: string
  name: string
  url: string | null
  source: string | null
  servings: number | null
  total_calories: number | null
  total_weight_grams: number | null
  ingredients: Ingredient[]
  cuisines: string[]
  meal_types: string[]
  dish_types: string[]
  diets: string[]
  cautions: string[]
}

export type SearchHit = {
  recipe_iri: string | null
  recipe_name: string | null
  score: number | null
}

export type ToolStep = {
  name: string
  duration_ms: number
}

export type ToolCall = {
  name: string
  arguments?: unknown
  result: string
  duration_ms?: number
  query?: string | null
  steps?: ToolStep[]
  pass?: number
}

export type RetrievalPass = {
  pass: number
  selection_ms: number
  condensed?: string
}

export type AskTrace = {
  total_ms: number
  tool_selection_ms: number
  retrieval_ms: number
  generation_ms: number
  context_chars: number
  passes?: RetrievalPass[]
  prompt_tokens?: number | null
  completion_tokens?: number | null
  context_length?: number | null
  max_input_tokens?: number | null
  max_output_tokens?: number | null
}

type AskResponse = {
  q: string
  tools: ToolCall[]
  results: string
  trace?: AskTrace
}

type SearchResponse = {
  q: string
  results: SearchHit[]
}

const iriLine = /^IRI:\s*(\S+)\s*$/gm

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(path)
  if (!response.ok) {
    throw new Error(`Request failed (${response.status})`)
  }
  return response.json() as Promise<T>
}

export function irisFromTools(tools: ToolCall[]): string[] {
  const iris: string[] = []
  for (const tool of tools) {
    for (const match of tool.result.matchAll(iriLine)) {
      const iri = match[1]
      if (iri && !iris.includes(iri)) {
        iris.push(iri)
      }
    }
  }
  return iris
}

export type EvalTool = {
  name: string
  arguments?: unknown
  result: string
}

export type RetrievalCaseSpec = {
  id: string
  question: string
  tools?: string[]
  arguments?: Record<string, unknown>
  names?: string[]
  expect_recipes?: boolean
}

export type GenerationCaseSpec = {
  id: string
  question: string
  context?: string
  must_mention?: string[]
  must_not_mention?: string[]
}

export type RetrievalCase = {
  id: string
  passed: boolean
  failures: string[]
  tools: EvalTool[]
  case?: RetrievalCaseSpec | null
}

export type GenerationCase = {
  id: string
  passed: boolean
  failures: string[]
  answer: string
  case?: GenerationCaseSpec | null
}

export type EvalReport<T> = {
  passed: number
  failed: number
  cases: T[]
}

export type EvalReports = {
  retrieval: EvalReport<RetrievalCase> | null
  generation: EvalReport<GenerationCase> | null
}

export function evalReports(): Promise<EvalReports> {
  return getJson("/eval/reports")
}

export function ask(q: string): Promise<AskResponse> {
  return getJson(`/ask?q=${encodeURIComponent(q)}`)
}

export function search(q: string): Promise<SearchResponse> {
  return getJson(`/search?q=${encodeURIComponent(q)}`)
}

export function resolveRecipe(iri: string): Promise<Recipe> {
  return getJson(`/graph/resolve?iri=${encodeURIComponent(iri)}`)
}

export async function resolveRecipes(iris: string[]): Promise<{
  recipes: Recipe[]
  missing: string[]
}> {
  const settled = await Promise.allSettled(iris.map((iri) => resolveRecipe(iri)))
  const recipes: Recipe[] = []
  const missing: string[] = []
  settled.forEach((result, index) => {
    if (result.status === "fulfilled") {
      recipes.push(result.value)
    } else {
      missing.push(iris[index] ?? "")
    }
  })
  return { recipes, missing }
}
