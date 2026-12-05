import type { ReactNode } from "react"
import { MarkdownView } from "@/components/markdown"
import { Badge } from "@/components/ui/badge"
import type { AskTrace, ToolCall } from "@/lib/api"
import { cn } from "@/lib/utils"

const STEP_LABELS: Record<string, string> = {
  embed: "Embed",
  vector_search: "Vector search",
  resolve: "Resolve",
  sparql: "SPARQL",
}

function formatDuration(ms: number): string {
  if (ms < 1000) {
    return `${Math.round(ms)} ms`
  }
  const seconds = ms / 1000
  const digits = seconds >= 10 ? 0 : 1
  return `${seconds.toFixed(digits)} s`
}

function formatCount(value: number): string {
  return value.toLocaleString()
}

function DurationBadge({
  ms,
  emphasis = false,
}: {
  ms: number
  emphasis?: boolean
}) {
  return (
    <Badge variant={emphasis ? "default" : "outline"}>{formatDuration(ms)}</Badge>
  )
}

function countLine(label: string, used: number, max?: number | null): string {
  if (max == null) {
    return `${label} ${formatCount(used)} tokens`
  }
  return `${label} ${formatCount(used)} / ${formatCount(max)} tokens`
}

function ContextNumbers({ trace }: { trace: AskTrace }) {
  return (
    <div className="flex flex-col gap-1">
      <p className="text-sm text-muted-foreground">
        Retrieved context: {formatCount(trace.context_chars)} characters.
      </p>
      {trace.prompt_tokens != null ? (
        <p className="text-sm text-muted-foreground">
          {countLine("Prompt", trace.prompt_tokens, trace.max_input_tokens)}
        </p>
      ) : null}
      {trace.completion_tokens != null ? (
        <p className="text-sm text-muted-foreground">
          {countLine("Completion", trace.completion_tokens, trace.max_output_tokens)}
        </p>
      ) : null}
      {trace.context_length != null ? (
        <p className="text-sm text-muted-foreground">
          Context window {formatCount(trace.context_length)} tokens
        </p>
      ) : null}
    </div>
  )
}

function DurationBar({ trace }: { trace: AskTrace }) {
  const retrieval = Math.max(trace.retrieval_ms, 0)
  const generation = Math.max(trace.generation_ms, 0)
  const total = retrieval + generation
  if (total <= 0) {
    return null
  }
  const retrievalShare = (retrieval / total) * 100

  return (
    <div className="flex flex-col gap-2">
      <div className="flex h-2 overflow-hidden rounded-full bg-muted">
        <div className="bg-foreground" style={{ width: `${retrievalShare}%` }} />
        <div
          className="bg-foreground/35"
          style={{ width: `${100 - retrievalShare}%` }}
        />
      </div>
      <div className="flex justify-between gap-4 text-xs text-muted-foreground">
        <span>Retrieval {formatDuration(retrieval)}</span>
        <span>Generation {formatDuration(generation)}</span>
      </div>
    </div>
  )
}

function TimelineNode({
  title,
  duration,
  emphasis = false,
  last = false,
  children,
}: {
  title: string
  duration?: number
  emphasis?: boolean
  last?: boolean
  children?: ReactNode
}) {
  return (
    <li className="flex gap-4">
      <div className="flex w-3 shrink-0 flex-col items-center">
        <span className="mt-1.5 size-2.5 shrink-0 rounded-full bg-foreground" />
        {last ? null : <span className="my-1 w-px flex-1 bg-border" />}
      </div>
      <div className={cn("flex min-w-0 flex-1 flex-col gap-3", last ? "" : "pb-8")}>
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="font-heading text-sm font-medium">{title}</h3>
          {duration != null ? (
            <DurationBadge ms={duration} emphasis={emphasis} />
          ) : null}
        </div>
        {children}
      </div>
    </li>
  )
}

function retrievalContext(tools: ToolCall[]): string {
  return tools
    .map((tool) => tool.result)
    .filter((result) => result)
    .join("\n\n")
}

function Fold({ title, children }: { title: string; children: ReactNode }) {
  return (
    <details className="group">
      <summary className="flex cursor-pointer list-none items-center gap-2 font-heading text-sm font-medium select-none [&::-webkit-details-marker]:hidden">
        <span
          aria-hidden
          className="inline-block text-muted-foreground transition-transform group-open:rotate-90"
        >
          ›
        </span>
        {title}
      </summary>
      <div className="pt-2">{children}</div>
    </details>
  )
}

function retrievalPasses(tools: ToolCall[], trace: AskTrace | null) {
  const reported = trace?.passes ?? []
  if (reported.length === 0) {
    return [
      {
        pass: 1,
        selection_ms: trace?.tool_selection_ms,
        condensed: undefined,
        tools,
      },
    ]
  }
  return reported.map((item) => ({
    pass: item.pass,
    selection_ms: item.selection_ms,
    condensed: item.condensed,
    tools: tools.filter((tool) => (tool.pass ?? 1) === item.pass),
  }))
}

function RetrievalResults({
  tools,
  trace,
}: {
  tools: ToolCall[]
  trace: AskTrace | null
}) {
  const condensed = trace?.passes?.find((item) => item.condensed != null)?.condensed
  const context = condensed ?? retrievalContext(tools)

  if (!context) {
    return (
      <section className="flex flex-col gap-2">
        <h4 className="font-heading text-sm font-medium">Retrieval results</h4>
        <p className="text-sm text-muted-foreground">No retrieved context.</p>
      </section>
    )
  }

  return (
    <Fold title="Retrieval results">
      <pre className="max-h-[32rem] overflow-auto font-mono text-xs whitespace-pre-wrap text-muted-foreground">
        {context}
      </pre>
    </Fold>
  )
}

function ToolBlock({ tool }: { tool: ToolCall }) {
  const steps = tool.steps ?? []

  return (
    <section className="flex min-w-0 flex-col gap-3 rounded-xl p-4 ring-1 ring-foreground/10">
      <div className="flex flex-wrap items-center gap-2">
        <h4 className="font-heading text-sm font-medium">{tool.name}</h4>
        {tool.duration_ms != null ? (
          <DurationBadge ms={tool.duration_ms} />
        ) : null}
      </div>
      {steps.length > 0 ? (
        <div className="flex flex-wrap gap-x-4 gap-y-1">
          {steps.map((step) => (
            <span
              key={step.name}
              className="font-mono text-xs text-muted-foreground"
            >
              {STEP_LABELS[step.name] ?? step.name} {formatDuration(step.duration_ms)}
            </span>
          ))}
        </div>
      ) : null}
      {tool.arguments != null ? (
        <div className="flex flex-col gap-1">
          <h5 className="text-xs font-medium text-muted-foreground">Parameters</h5>
          <pre className="overflow-x-auto font-mono text-xs whitespace-pre-wrap">
            {JSON.stringify(tool.arguments, null, 2)}
          </pre>
        </div>
      ) : null}
      {tool.name === "query_recipes" ? (
        <div className="flex flex-col gap-1">
          <h5 className="text-xs font-medium text-muted-foreground">Query</h5>
          {tool.query ? (
            <pre className="overflow-x-auto font-mono text-xs whitespace-pre-wrap">
              {tool.query}
            </pre>
          ) : (
            <p className="text-sm text-muted-foreground">No query.</p>
          )}
        </div>
      ) : null}
      {tool.result ? (
        <Fold title="Result">
          <pre className="max-h-80 overflow-auto font-mono text-xs whitespace-pre-wrap text-muted-foreground">
            {tool.result}
          </pre>
        </Fold>
      ) : (
        <p className="text-sm text-muted-foreground">No result.</p>
      )}
    </section>
  )
}

export function DebugTimeline({
  question,
  answer,
  tools,
  trace,
}: {
  question: string
  answer?: string
  tools: ToolCall[]
  trace: AskTrace | null
}) {
  const retrievalSlower =
    trace != null && trace.retrieval_ms > trace.generation_ms
  const generationSlower =
    trace != null && trace.generation_ms > trace.retrieval_ms

  return (
    <div className="flex flex-col gap-6">
      {trace ? <DurationBar trace={trace} /> : null}
      <ol>
        <TimelineNode title="Question">
          <p className="text-sm">{question}</p>
        </TimelineNode>
        <TimelineNode
          title="Retrieval"
          duration={trace?.retrieval_ms}
          emphasis={retrievalSlower}
        >
          <div className="flex flex-col gap-6">
            {retrievalPasses(tools, trace).map((item) => (
              <section key={item.pass} className="flex flex-col gap-3">
                <div className="flex flex-wrap items-center gap-2">
                  <h4 className="font-heading text-sm font-medium">Look {item.pass}</h4>
                  {item.selection_ms != null ? (
                    <p className="text-sm text-muted-foreground">
                      {item.pass > 1 ? "Condense" : "Tool selection"}{" "}
                      {formatDuration(item.selection_ms)}
                    </p>
                  ) : null}
                </div>
                {item.condensed != null ? (
                  <Fold title="Selected">
                    <pre className="max-h-80 overflow-auto font-mono text-xs whitespace-pre-wrap text-muted-foreground">
                      {item.condensed}
                    </pre>
                  </Fold>
                ) : item.tools.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No tools.</p>
                ) : (
                  <div
                    className={cn(
                      "grid grid-cols-1 gap-3",
                      item.tools.length > 1 && "md:grid-flow-col md:auto-cols-fr",
                    )}
                  >
                    {item.tools.map((tool, index) => (
                      <ToolBlock key={`${item.pass}-${tool.name}-${index}`} tool={tool} />
                    ))}
                  </div>
                )}
              </section>
            ))}
          </div>
          <RetrievalResults tools={tools} trace={trace} />
        </TimelineNode>
        <TimelineNode
          title="Generation"
          duration={trace?.generation_ms}
          emphasis={generationSlower}
        >
          {trace ? (
            <ContextNumbers trace={trace} />
          ) : (
            <p className="text-sm text-muted-foreground">
              Answer written from the retrieved context.
            </p>
          )}
        </TimelineNode>
        <TimelineNode title="Result" duration={trace?.total_ms} last>
          {answer ? (
            <Fold title="Answer">
              <MarkdownView>{answer}</MarkdownView>
            </Fold>
          ) : (
            <p className="text-sm text-muted-foreground">No result.</p>
          )}
        </TimelineNode>
      </ol>
    </div>
  )
}
