# Run the sample app

This is the recommended way to run the project. It uses the 250 prepared
recipes in `data/sample/`, so it does not require Python or the full dataset.

## Requirements

- Docker Desktop is installed and running.
- You have a DTU CampusAI API key.

Run all commands below from the project root.

## First run

1. Create your local environment file:

   ```sh
   cp .env.example .env
   ```

2. Open `.env` and set your CampusAI key:

   ```text
   DTU_CAMPUS_AI_KEY=your-key
   ```

3. Load the bundled graph and vectors:

   ```sh
   sh setup-sample.sh
   ```

4. Build and start the app:

   ```sh
   docker compose up --build
   ```

The first run downloads Docker images and the embedding model, so it can take
a few minutes. Wait until the API reports that it has started.

Open:

- App: http://localhost:8080
- API documentation: http://localhost:8000/docs
- Health check: http://localhost:8000/health

## Later runs

The sample data remains in Docker volumes. Start the app with:

```sh
docker compose up
```

Stop it with `Ctrl+C`. To stop containers started in the background, run:

```sh
docker compose down
```

## Reset the sample data

This deletes the project’s Qdrant and Fuseki volumes:

```sh
docker compose down -v
sh setup-sample.sh
docker compose up --build
```

For all 39,447 recipes, follow the [full dataset instructions](full_app.md).