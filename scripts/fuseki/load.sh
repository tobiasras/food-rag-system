#!/bin/sh
set -eu

cd "$(dirname "$0")/../.."

file=data/knowledge_graph/recipes.nt

graph="${FUSEKI_RECIPES_GRAPH:-https://example.org/graph/recipes}"

test -s "$file"
docker compose stop fuseki

# loads recipes nt
docker compose run --rm --no-deps \
  --env "FUSEKI_RECIPES_GRAPH=$graph" \
  --entrypoint /bin/sh fuseki -c '
    set -eu
    rm -rf /fuseki-base/databases/tdb
    java -cp "$FUSEKI_HOME/fuseki-server.jar:/javalibs/*" \
      tdb2.tdbloader \
      --loc=/fuseki-base/databases/tdb \
      --graph="$FUSEKI_RECIPES_GRAPH" \
      /data/knowledge_graph/recipes.nt
  '

docker compose up -d fuseki