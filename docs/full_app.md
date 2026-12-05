# Run the full app

This version builds the knowledge graph and vector index for all 39,447
recipes. Use the [sample version](sample_app.md) for a faster demonstration.

The full setup takes considerably longer and needs more disk space because it
creates the graph, downloads an embedding model, embeds every recipe, and
loads both databases.

## Requirements

- Docker Desktop is installed and running.
- Python 3 is installed.
- You have a DTU CampusAI API key.
- You have downloaded the
  [Recipes with Nutrition dataset](https://huggingface.co/datasets/datahiveai/recipes-with-nutrition).

Run all commands below from the project root.

## First run

1. Save the downloaded CSV at exactly:

   ```text
   data/recipes.csv
   ```

2. Create your local environment file:

   ```sh
   cp .env.example .env
   ```

3. Open `.env` and set your CampusAI key:

   ```text
   DTU_CAMPUS_AI_KEY=your-key
   ```

4. Create a Python virtual environment and install the setup dependencies:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   python -m pip install -r requirements-setup.txt
   ```

5. Build and load the full knowledge graph and vector index:

   ```sh
   sh setup.sh
   ```

   This creates:

   - `data/knowledge_graph/recipes.nt`
   - `data/vectors/recipes.parquet`

6. Build and start the app:

   ```sh
   docker compose up --build
   ```

Open:

- App: http://localhost:8080
- API documentation: http://localhost:8000/docs
- Health check: http://localhost:8000/health

## Later runs

The generated files and loaded Docker volumes are retained. Start the app with:

```sh
docker compose up
```

Stop it with `Ctrl+C`, or run `docker compose down` from another terminal.

## Reload existing generated files

If `recipes.nt` and `recipes.parquet` already exist but the Docker volumes were
removed, reload them without regenerating or embedding the recipes:

```sh
source .venv/bin/activate
sh setup.sh --load-only
docker compose up --build
```

## Rebuild the full data

To regenerate both files from `data/recipes.csv` and replace the loaded
Qdrant and Fuseki data:

```sh
source .venv/bin/activate
sh setup.sh
```

The sample and full versions use the same Docker volumes. Running either setup
script replaces the currently loaded recipe data.
