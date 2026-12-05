import httpx

from config import FUSEKI_URL

# Dataset from fuseki/assembler.ttl. unionDefaultGraph is on, so a query
# against the default graph sees the recipes named graph.
DATASET = "ds"
RECIPES_GRAPH = "https://example.org/graph/recipes"

PREFIXES = """\
PREFIX recipe: <https://example.org/recipe/>
PREFIX schema: <https://schema.org/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
"""

# Fuseki's default query timeout is 60s. Stay above that so a slow query
# returns Fuseki's error instead of the client dropping the connection.
client = httpx.AsyncClient(
    base_url=f"{FUSEKI_URL.rstrip('/')}/{DATASET}",
    timeout=65.0,
)


async def query(sparql: str) -> dict:
    """Run a SELECT or ASK query. SELECT JSON is easiest to read with rows()."""
    
    response = await client.post(
        "/sparql",
        content=sparql,
        headers={
            "Content-Type": "application/sparql-query; charset=utf-8",
            "Accept": "application/sparql-results+json",
        },
    )
    response.raise_for_status()
    return response.json()


def rows(result: dict) -> list[dict[str, str]]:
    """Flatten a SELECT result into one dict per binding."""
    return [
        {name: cell["value"] for name, cell in binding.items()}
        for binding in result["results"]["bindings"]
    ]


async def update(sparql: str) -> None:
    """Execute a SPARQL update and raise when Fuseki rejects it."""
    response = await client.post(
        "/update",
        content=sparql,
        headers={"Content-Type": "application/sparql-update; charset=utf-8"},
    )
    response.raise_for_status()


async def close() -> None:
    """Close the shared asynchronous Fuseki client."""
    await client.aclose()
