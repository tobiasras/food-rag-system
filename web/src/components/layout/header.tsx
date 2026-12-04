import type { ReactNode } from "react"

export function Header({
  onHome,
  children,
}: {
  onHome: () => void
  children?: ReactNode
}) {
  return (
    <header className="fixed top-0 right-0 left-0 z-50 h-[var(--header-height)] bg-white">
      <div className="flex h-full items-center justify-between gap-6 px-6 md:px-10">
        <a
          href="/"
          onClick={(event) => {
            event.preventDefault()
            onHome()
          }}
          className="font-heading text-lg font-semibold tracking-tight text-foreground"
        >
          Recipes RAG
        </a>
        {children}
      </div>
    </header>
  )
}
