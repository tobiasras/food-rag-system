# Recipe RAG

Recipe RAG, A RAG system for finding recipes. 

A question can name a dish, or it can state constraints such as ingredients, cuisine, diet, and a calorie limit. The API retrieves matching recipes and writes an answer that cites them.

The collection lives in two stores that share the same recipe IRIs. 

- Qdrant holds a vector for each recipe name and ingredient list. 
- Apache Jena Fuseki holds a knowledge graph of recipes, ingredients, nutrition, cuisines, meal types, diets, and cautions. The graph is built from `data/recipes.csv` and checked against the SHACL shapes in `data/ontology/` before it is loaded.

## Dataset

This project uses DataHive's [Recipes with Nutrition](https://huggingface.co/datasets/datahiveai/recipes-with-nutrition) dataset, a collection of 39,447 recipes with ingredients, nutritional information, cuisine and meal classifications, diet labels, and source URLs. The dataset is licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

For demonstrations, the repository includes a prepared 250-recipe knowledge
graph and vector sample in `data/sample/`.

## System architecture

| Service  | Role                                                                    | Default URL           |
| -------- | ----------------------------------------------------------------------- | --------------------- |
| `web`    | React UI. In Compose, nginx serves the build.                           | http://localhost:8080 |
| `api`    | Python FastAPI: Ask, search, graph lookup, health, and eval reports.    | http://localhost:8000 |
| `qdrant` | Vector index. Each point payload stores `recipe_iri` and `recipe_name`. | http://localhost:6333 |
| `fuseki` | SPARQL store. The recipe graph is `https://example.org/graph/recipes`.  | http://localhost:3030 |

The API embeds queries locally with `BAAI/bge-small-en-v1.5`. Chat completions go to [DTU CampusAI](https://api.campusai.compute.dtu.dk/v1). The default chat model is `chat` with reasoning turned off.

Recipe IRIs are deterministic. A recipe with a URL is identified by a hash of that URL, so the vector index and the graph point at the same resource.

## API description

Interactive docs are at http://localhost:8000/docs once the API is running.

| Method | Path | What it does |
| --- | --- | --- |
| `GET` | `/` | Service name, status, embedding model, and chat model. |
| `GET` | `/health` | Pings Qdrant and Fuseki. Returns `503` when either check fails. |
| `GET` | `/ask?q=` | Runs the RAG pipeline. Returns the answer, the tool calls, and a timing trace. |
| `GET` | `/search?q=&limit=` | Embeds `q` and returns the nearest recipes (`recipe_iri`, `recipe_name`, `score`). `limit` is 1–50, default 10. |
| `GET` | `/graph/resolve?iri=` | Loads one recipe from Fuseki: name, URL, servings, calories, ingredients, cuisine, meal type, dish type, diet, and cautions. |
| `GET` | `/eval/reports` | Latest retrieval and generation eval reports, joined with their case files. |
| `GET` | `/test?text=` | Embeds `text` and returns the vector. Used to check the embedder. |

`/ask` is the only route that calls the language model to choose tools and write an answer. `/search` is vector search only. The UI search box calls `/search`, then `/graph/resolve` for each hit.

## How the RAG system works

`GET /ask` runs four steps.

**1. Choose tools.** The chat model sees the question and two tools.

- `search_recipes` embeds a dish name or a short description and searches Qdrant. Each hit is loaded from Fuseki and turned into text (name, URL, ingredients, labels, score).
- `query_recipes` turns structured filters into SPARQL. Filters cover ingredients, excluded ingredients, cuisine, meal type, dish type, diet, excluded cautions, and a maximum calorie total for the whole recipe. Every supplied filter must match. Results are ranked by how closely labels match the terms, then loaded from Fuseki the same way.

The model calls `search_recipes` for a dish name or a loose description, `query_recipes` when the question states ingredients, a cuisine, a meal or dish type, a diet, a caution, or a calorie limit, and both when a dish name comes with a hard constraint. A question that needs no recipes gets no tool call. The prompt assumes a main course unless the question names another meal type.

**2. Retrieve.** Each tool call runs against Qdrant, Fuseki, or both. Tool arguments, the SPARQL text when there is one, and step timings are kept for the debug view.

**3. Condense.** After retrive, a second model call judges the retrived text it. It copies the best matching, including the URL and every field, and keeps the best recipes. If the text is not good enough, it replies `Not enough information` and the answer is generated with an empty context.

**4. Answer.** A final model call writes one reply from the question and its context. It starts with the answer, uses only the recipes that fit, and includes each recipe URL with a short description. With no recipes in the context, it does not invent one.

The response trace records tool-selection time, retrieval time, the condense pass, generation time, context size, and token counts.



## Evaluation results

In the latest recorded evaluation run, retrieval passed **36 of 60 cases
(60%)**, while generation passed **53 of 60 cases (88.3%)**.

The retrieval pipeline handled many direct recipe searches and common
structured constraints correctly. Most failures came from selecting the wrong
tool or mapping a constraint to the wrong argument, especially `diets`,
`meal_types`, `dish_types`, and `exclude_cautions`. Some strict combinations
also returned no recipes.

Generation was considerably more reliable. Six failures occurred because the
answer gave the requested fact but omitted the expected recipe name. One
additional answer mentioned a recipe that the test expected it to exclude.
These results indicate that retrieval routing and argument selection are the
main areas for improvement.

The evaluations call a language model, so individual results can vary between
runs. The complete case results are available through the **Evals** page and
`GET /eval/reports`.


## Conclusion
Overall, the project achieved its main goals. The ontology works well, and the
language model generally produces useful answers. The main area for improvement
is retrieval, where the model sometimes selects a suboptimal tool or maps a
constraint to the wrong argument.

Dataset quality also affects the results. I found several inconsistent labels;
for example, a barbecue baby back ribs recipe was labeled as vegan. Although
the generation stage often avoids presenting these mismatches, cleaning the
source data and improving retrieval routing would make the system more
reliable.

## Use of AI

I used AI assistance in the following areas:

**Documentation**

I used AI to review my writing, improve its phrasing, and summarize parts of
the codebase. I reviewed all generated text and revised much of it. The overall structure was creted on my own.

**Ontology**

I used an LLM to help set up the ontology.

**API**

I used LLMs to help set up the Fuseki, Qdrant, and OpenAI clients, as well as
some boilerplate code. My usual process was to create the files and empty
functions, connect the components, and write comments describing the intended
behavior. I then asked the AI to complete the individual functions. This
approach helped me maintain an overview of the implementation instead of
allowing an LLM agent to make large, unsupervised changes.

**Web UI**

The web interface was fully implemented using LLM coding agents, very litte interaction.


i use a tool that makes all llm changes as pull requests so i can always review the changes


# HOW TO RUN

There are two ways to run the app:

1. **[Sample version (recommended)](docs/sample_app.md)** — loads 250 prepared

   recipes using Docker only. No Python installation or dataset download is
      required.
2. **[Full dataset](docs/full_app.md)** — builds the graph and embeddings for

   all 39,447 recipes. This requires Python, the source dataset, more disk
      space, and significantly more setup time.

## Evaluation tests

The project includes retrieval and generation evaluations in `api/eval/`.
After loading the recipe data and starting the app, run both evaluation suites
inside the API container:

```sh
docker compose exec api sh eval/run.sh
```

The retrieval evaluation checks whether the model selects the expected tools,
produces the expected arguments, and retrieves the expected recipes. The
generation evaluation checks the generated answers for required and forbidden
phrases.

The command prints the result of every case and exits with a non-zero status if
any case fails. It also writes JSON reports that can be viewed from the
**Evals** page in the web app or through `GET /eval/reports`. Because these
evaluations call the configured language model, they require a valid
`DTU_CAMPUS_AI_KEY`, and results may vary slightly between runs. are intended to be un on the full dataset



