#!/bin/sh
set -eu

cd "$(dirname "$0")/../.."

file=data/vectors/recipes.parquet

test -s "$file"
docker compose up -d qdrant

if [ -n "${QDRANT_URL:-}" ]; then
    url="$QDRANT_URL"
else
    published=$(docker compose port qdrant 6333)
    port=${published##*:}
    url="http://127.0.0.1:${port}"
fi

i=0
while ! curl -sf "${url}/readyz" >/dev/null; do
    i=$((i + 1))
    if [ "$i" -gt 60 ]; then
        echo "Qdrant did not become ready at ${url}" >&2
        exit 1
    fi
    sleep 1
done

QDRANT_URL="$url" python3 scripts/qdrant/load.py
