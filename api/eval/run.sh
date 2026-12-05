#!/bin/sh
set -u

dir=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
root=$(CDPATH= cd -- "$dir/../.." && pwd)
env_file="$root/.env"

if [ -f "$env_file" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$env_file"
  set +a
fi

if [ -z "${DTU_CAMPUS_AI_KEY:-}" ]; then
  echo "DTU_CAMPUS_AI_KEY is not set. Add it to .env or the environment." >&2
  exit 1
fi

# Compose hostnames only resolve inside the API container.
if [ ! -f /.dockerenv ]; then
  QDRANT_URL="http://127.0.0.1:${QDRANT_HTTP_PORT:-6333}"
  FUSEKI_URL="http://127.0.0.1:${FUSEKI_PORT:-3030}"
  export QDRANT_URL FUSEKI_URL
fi

failed=""

for name in retrieval.py generation.py; do
  printf '\n=== %s ===\n' "$name"
  if ! python "$dir/$name"; then
    failed="$failed $name"
  fi
done

if [ -n "$failed" ]; then
  printf '\nfailed:%s\n' "$failed"
  exit 1
fi

printf '\nboth evals passed\n'
