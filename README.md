devmode:

```
docker compose stop api
docker compose run --rm --service-ports -e WATCHFILES_FORCE_POLLING=true -v "$PWD/api:/app" api uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```