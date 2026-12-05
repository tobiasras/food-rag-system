UI: http://localhost:8080 with `docker compose up`.

While the API is in devmode below, run the UI from `web/` with `npm run dev`. Vite proxies `/ask`, `/search`, and `/graph` to `API_PROXY_TARGET` (default `http://localhost:8000`).

devmode:

```
docker compose stop api
docker compose run --rm --service-ports -e WATCHFILES_FORCE_POLLING=true -v "$PWD/api:/app" api uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Run both evals (retrieval, then generation). Qdrant and Fuseki need to be up. The script loads `.env` and, outside Docker, uses the published localhost ports.

```
sh api/eval/run.sh
```