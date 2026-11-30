#!/bin/sh
# Create the recipe knowledge graph and vector index, then load both.
# Pass --load-only to skip creation and load the existing files.

set -eu

cd "$(dirname "$0")"

load_only=0
if [ "${1:-}" = "--load-only" ]; then
    load_only=1
elif [ -n "${1:-}" ]; then
    echo "Usage: sh setup.sh [--load-only]" >&2
    exit 1
fi

if [ "$load_only" -eq 0 ]; then
    echo ""
    echo "==> Create data/knowledge_graph/recipes.nt"
    python3 scripts/knowledge_graph/create_knowledge_graph.py

    echo ""
    echo "==> Create data/vectors/recipes.parquet"
    python3 scripts/setup_vector_db/create_vectors.py
fi

echo ""
echo "==> Load the graph into Fuseki"
sh scripts/fuseki/load.sh

echo ""
echo "==> Load the vectors into Qdrant"
sh scripts/qdrant/load.sh

echo ""
echo "Knowledge graph and vector index are ready."
