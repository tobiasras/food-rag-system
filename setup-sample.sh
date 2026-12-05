#!/bin/sh
# Load the bundled demonstration graph and vector index using Docker only.

set -eu

cd "$(dirname "$0")"

echo ""
echo "==> Load the sample graph into Fuseki"
sh scripts/fuseki/load.sh data/sample/recipes.nt

echo ""
echo "==> Load the sample vectors into Qdrant"
sh scripts/qdrant/load.sh data/sample/recipes.parquet

echo ""
echo "Sample data is ready. Start the app with: docker compose up --build"
