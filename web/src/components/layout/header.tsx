import { Container } from "@/components/layout/container"

export function Header() {
  return (
    <header className="fixed top-0 right-0 left-0 z-50 h-[var(--header-height)] bg-white">
      <Container className="flex h-full items-center">
        <a
          href="/"
          className="font-heading text-lg font-semibold tracking-tight text-foreground"
        >
          Recipes
        </a>
      </Container>
    </header>
  )
}
