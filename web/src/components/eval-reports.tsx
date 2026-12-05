import { useEffect, useState, type ReactNode } from "react"
import { Badge } from "@/components/ui/badge"
import {
  evalReports,
  type EvalReport,
  type EvalReports,
  type GenerationCase,
  type RetrievalCase,
} from "@/lib/api"

type Load =
  | { status: "loading" }
  | { status: "error" }
  | { status: "ready"; reports: EvalReports }

function Fold({ title, children }: { title: string; children: ReactNode }) {
  return (
    <details className="group">
      <summary className="flex cursor-pointer list-none items-center gap-2 text-xs font-medium text-muted-foreground select-none [&::-webkit-details-marker]:hidden">
        <span
          aria-hidden
          className="inline-block transition-transform group-open:rotate-90"
        >
          ›
        </span>
        {title}
      </summary>
      <div className="pt-2">{children}</div>
    </details>
  )
}

function ReportSummary({ report }: { report: EvalReport<unknown> }) {
  const total = report.passed + report.failed
  return (
    <p className="text-sm text-muted-foreground">
      {report.passed}/{total} passed
      {report.failed > 0 ? ` · ${report.failed} failed` : ""}
    </p>
  )
}

function CaseHeading({ id, passed }: { id: string; passed: boolean }) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Badge variant={passed ? "outline" : "destructive"}>
        {passed ? "Pass" : "Fail"}
      </Badge>
      <h3 className="font-heading text-sm font-medium">{id}</h3>
    </div>
  )
}

function FailureList({ failures }: { failures: string[] }) {
  if (failures.length === 0) {
    return null
  }
  return (
    <ul className="flex flex-col gap-1 text-sm text-destructive">
      {failures.map((failure) => (
        <li key={failure}>{failure}</li>
      ))}
    </ul>
  )
}

function lines(items: string[] | undefined): string {
  return items && items.length > 0 ? items.join(", ") : "none"
}

function RetrievalCaseRow({ item }: { item: RetrievalCase }) {
  const spec = item.case
  const actual = item.tools.map((tool) => tool.name)

  return (
    <article className="flex flex-col gap-2 rounded-xl p-4 ring-1 ring-foreground/10">
      <CaseHeading id={item.id} passed={item.passed} />
      {spec ? <p className="text-sm">{spec.question}</p> : null}
      <p className="text-sm text-muted-foreground">
        Expected {lines(spec?.tools)} · Got {lines(actual)}
      </p>
      <FailureList failures={item.failures} />
      {spec ? (
        <Fold title="Case">
          <div className="flex flex-col gap-2 text-sm">
            {spec.arguments != null ? (
              <div className="flex flex-col gap-1">
                <p className="text-xs font-medium text-muted-foreground">Arguments</p>
                <pre className="overflow-x-auto font-mono text-xs whitespace-pre-wrap">
                  {JSON.stringify(spec.arguments, null, 2)}
                </pre>
              </div>
            ) : null}
            {spec.names && spec.names.length > 0 ? (
              <p>Names: {spec.names.join(", ")}</p>
            ) : null}
            {spec.expect_recipes ? <p>Expect recipes</p> : null}
          </div>
        </Fold>
      ) : null}
      <Fold title="Tools">
        <div className="flex flex-col gap-3">
          {item.tools.length === 0 ? (
            <p className="text-sm text-muted-foreground">No tools.</p>
          ) : (
            item.tools.map((tool, index) => (
              <section key={`${tool.name}-${index}`} className="flex flex-col gap-2">
                <h4 className="font-heading text-xs font-medium">{tool.name}</h4>
                {tool.arguments != null ? (
                  <pre className="overflow-x-auto font-mono text-xs whitespace-pre-wrap">
                    {JSON.stringify(tool.arguments, null, 2)}
                  </pre>
                ) : null}
                {tool.result ? (
                  <pre className="max-h-80 overflow-auto font-mono text-xs whitespace-pre-wrap text-muted-foreground">
                    {tool.result}
                  </pre>
                ) : (
                  <p className="text-sm text-muted-foreground">No result.</p>
                )}
              </section>
            ))
          )}
        </div>
      </Fold>
    </article>
  )
}

function GenerationCaseRow({ item }: { item: GenerationCase }) {
  const spec = item.case

  return (
    <article className="flex flex-col gap-2 rounded-xl p-4 ring-1 ring-foreground/10">
      <CaseHeading id={item.id} passed={item.passed} />
      {spec ? <p className="text-sm">{spec.question}</p> : null}
      {spec?.must_mention && spec.must_mention.length > 0 ? (
        <p className="text-sm text-muted-foreground">
          Must mention {spec.must_mention.join(", ")}
        </p>
      ) : null}
      {spec?.must_not_mention && spec.must_not_mention.length > 0 ? (
        <p className="text-sm text-muted-foreground">
          Must not mention {spec.must_not_mention.join(", ")}
        </p>
      ) : null}
      <FailureList failures={item.failures} />
      {spec ? (
        <Fold title="Case">
          {spec.context ? (
            <pre className="max-h-80 overflow-auto font-mono text-xs whitespace-pre-wrap text-muted-foreground">
              {spec.context}
            </pre>
          ) : (
            <p className="text-sm text-muted-foreground">No context.</p>
          )}
        </Fold>
      ) : null}
      <Fold title="Answer">
        {item.answer ? (
          <pre className="max-h-80 overflow-auto font-mono text-xs whitespace-pre-wrap text-muted-foreground">
            {item.answer}
          </pre>
        ) : (
          <p className="text-sm text-muted-foreground">No answer.</p>
        )}
      </Fold>
    </article>
  )
}

function ReportColumn<T extends { id: string; passed: boolean }>({
  title,
  report,
  failedOnly,
  renderCase,
}: {
  title: string
  report: EvalReport<T> | null
  failedOnly: boolean
  renderCase: (item: T) => ReactNode
}) {
  const cases = (report?.cases ?? [])
    .filter((item) => (failedOnly ? !item.passed : true))
    .slice()
    .sort((a, b) => Number(a.passed) - Number(b.passed))

  return (
    <section className="flex min-w-0 flex-col gap-4">
      <div className="flex flex-col gap-1">
        <h2 className="font-heading text-lg font-medium">{title}</h2>
        {report ? (
          <ReportSummary report={report} />
        ) : (
          <p className="text-sm text-muted-foreground">No report yet.</p>
        )}
      </div>
      {report && cases.length === 0 ? (
        <p className="text-sm text-muted-foreground">No failed cases.</p>
      ) : (
        <div className="flex flex-col gap-3">
          {cases.map((item) => (
            <div key={item.id}>{renderCase(item)}</div>
          ))}
        </div>
      )}
    </section>
  )
}

export function EvalReportsView() {
  const [load, setLoad] = useState<Load>({ status: "loading" })
  const [failedOnly, setFailedOnly] = useState(false)

  useEffect(() => {
    let current = true
    evalReports()
      .then((reports) => {
        if (current) {
          setLoad({ status: "ready", reports })
        }
      })
      .catch(() => {
        if (current) {
          setLoad({ status: "error" })
        }
      })
    return () => {
      current = false
    }
  }, [])

  if (load.status === "loading") {
    return <p className="text-sm text-muted-foreground">Loading reports…</p>
  }
  if (load.status === "error") {
    return <p className="text-sm text-destructive">Could not load eval reports.</p>
  }

  const { reports } = load

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="flex flex-col gap-2">
          <h1 className="font-heading text-4xl font-semibold tracking-tight text-foreground md:text-5xl">
            Evals
          </h1>
          <p className="max-w-lg text-base text-muted-foreground md:text-lg">
            Latest retrieval and generation reports.
          </p>
        </div>
        <button
          type="button"
          className="text-sm text-muted-foreground underline-offset-4 hover:underline"
          onClick={() => setFailedOnly((value) => !value)}
        >
          {failedOnly ? "Show all" : "Failed only"}
        </button>
      </div>
      <div className="grid grid-cols-1 gap-8 md:grid-cols-2">
        <ReportColumn
          title="Retrieval"
          report={reports.retrieval}
          failedOnly={failedOnly}
          renderCase={(item) => <RetrievalCaseRow item={item} />}
        />
        <ReportColumn
          title="Generation"
          report={reports.generation}
          failedOnly={failedOnly}
          renderCase={(item) => <GenerationCaseRow item={item} />}
        />
      </div>
    </div>
  )
}
