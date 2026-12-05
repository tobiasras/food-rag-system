#!/bin/sh
set -eu

cd "$(dirname "$0")/../.."

file=${1:-data/knowledge_graph/recipes.nt}

graph="${FUSEKI_RECIPES_GRAPH:-https://example.org/graph/recipes}"

test -s "$file"

case "$file" in
    data/*) container_file="/data/${file#data/}" ;;
    *)
        echo "Graph file must be inside data/: $file" >&2
        exit 1
        ;;
esac

docker compose stop fuseki

# loads recipes nt
docker compose run --rm --no-deps \
  --env "FUSEKI_RECIPES_GRAPH=$graph" \
  --env "FUSEKI_DATA_FILE=$container_file" \
  --entrypoint /bin/sh fuseki -c '
    set -eu
    rm -rf /fuseki-base/databases/tdb
    java -cp "$FUSEKI_HOME/fuseki-server.jar:/javalibs/*" \
      tdb2.tdbloader \
      --loc=/fuseki-base/databases/tdb \
      --graph="$FUSEKI_RECIPES_GRAPH" \
      "$FUSEKI_DATA_FILE"
  '

docker compose up -d fuseki