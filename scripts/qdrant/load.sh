#!/bin/sh
set -eu

cd "$(dirname "$0")/../.."

file=${1:-data/vectors/recipes.parquet}

test -s "$file"

case "$file" in
    data/*) container_file="/data/${file#data/}" ;;
    *)
        echo "Vector file must be inside data/: $file" >&2
        exit 1
        ;;
esac

docker compose --profile tools run --rm --build \
    --env "VECTORS_PATH=$container_file" \
    qdrant-loader
