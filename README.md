# AI Flow Builder

[![CI](https://github.com/harshu6397/ai-workflow-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/harshu6397/ai-workflow-engine/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-47A248?logo=mongodb&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?logo=redis&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

Build AI workflows as graphs and run them with a step-by-step trace.

Each **node** is a step: a prompt template, an LLM call (OpenAI, Groq, Mistral or a local Ollama model), a text transform or a JSON extraction. **Edges** pass one step's outputs into the next. The backend checks the graph, works out the run order, runs every node with a timeout and records what each step received, returned and how long it took.

![AI Flow Builder UI: a four-node workflow that summarises text and translates it to Hindi, with the step-by-step trace](docs/screenshot.jpg)

## Features

- **Graph workflow engine:** run order by topological sort (Kahn's algorithm), loop detection, and all problems reported in one response.
- **Multiple LLM providers behind one async client:** OpenAI, Groq and Mistral (OpenAI-compatible APIs) plus Ollama for local models.
- **Safe by design:** users choose from built-in node types and set their params. No user code ever runs on the server. Templates use plain dictionary lookups only, and regexes run with a timeout.
- **Step-by-step trace:** inputs, outputs, timing, model and token counts for every node. Runs are saved, so you can look back at past results.
- **LLM reply cache in Redis:** the same prompt and settings come back from cache in under a millisecond instead of calling the API again.
- **Multi-user and private:** JWT auth with bcrypt passwords. Every query is scoped to its owner, and other users' data returns 404.
- **Reusable components:** save a configured node (for example, "Groq llama, temperature 0.2") and use it in any workflow.
- **Built-in web UI** at `/` with a graph view, run panel, JSON editor and history, plus Swagger docs at `/docs`.
- **28 tests** run on GitHub Actions. They use an in-memory database and a fake LLM, so no keys or services are needed.

## How it works

```mermaid
flowchart LR
    UI[Web UI / API client] -->|JWT| API[FastAPI routes]
    API --> S[Services<br/>ownership checks]
    S --> V[Graph check<br/>types, params, edges, loops]
    V --> E[Executor<br/>run order + timeouts + trace]
    E --> N{Node types}
    N --> T[prompt_template]
    N --> L[llm]
    N --> X[text_transform]
    N --> J[json_extract]
    L --> C[(Redis cache)]
    C -.miss.-> P[OpenAI / Groq / Mistral / Ollama]
    S --> M[(MongoDB<br/>users, workflows,<br/>components, executions)]
```

**What a node sees:** the workflow input plus the outputs of its direct parents. A template like `Translate to {language}: {text}` can use `language` from the input and `text` from the previous LLM node. The run's result is the merged output of the final nodes, the ones nothing else depends on. If a node fails, the run stops and the nodes after it are marked `skipped`.

## Node types

| Type | What it does | Main params | Output |
|---|---|---|---|
| `prompt_template` | Fills `{placeholders}` from the input or earlier nodes | `template`, `output_key` | `prompt` |
| `llm` | Calls an LLM | `provider`, `model`, `prompt`, `system`, `temperature`, `max_tokens` | `text` |
| `text_transform` | `trim`, `lower`, `upper`, `replace`, `regex_extract`, `split`, `truncate` | `operation`, `field`, `output_key` | `text` |
| `json_extract` | Parses JSON (strips the ```` ```json ```` fences LLMs add) and picks fields | `field`, `paths` | one value per path |

`GET /api/v1/nodes` returns the JSON schema of every node's params.

## Quick start (Docker)

```bash
git clone https://github.com/harshu6397/ai-workflow-engine.git
cd ai-workflow-engine
cp .env.example .env        # set SECRET_KEY and at least one provider key
docker compose up -d --build
```

Then open **http://localhost:8000**, create an account and start from one of the examples. "Extract emails" needs no API key.

**Local models with Ollama (no API key needed):**

```bash
docker compose --profile ollama up -d
docker compose exec ollama ollama pull llama3.2:1b
```

Use `"provider": "ollama"` in an `llm` node.

## Example: build and run a workflow with the API

```bash
API=http://localhost:8000/api/v1
TOKEN=$(curl -s -X POST $API/register -H 'Content-Type: application/json' \
  -d '{"email":"you@example.com","username":"you","password":"password123"}' | jq -r .data.access_token)

WORKFLOW=$(curl -s -X POST $API/workflows -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{
  "name": "Summarise and translate",
  "nodes": [
    {"id": "build_prompt", "type": "prompt_template", "params": {"template": "Summarise in two sentences:\n\n{text}"}},
    {"id": "summarise", "type": "llm", "params": {"provider": "openai", "prompt": "{prompt}", "temperature": 0.2}},
    {"id": "translate", "type": "llm", "params": {"provider": "openai", "prompt": "Translate to {language}:\n\n{text}"}}
  ],
  "edges": [
    {"source": "build_prompt", "target": "summarise"},
    {"source": "summarise", "target": "translate"}
  ]
}' | jq -r .data.id)

curl -s -X POST $API/workflows/$WORKFLOW/run -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"input": {"text": "FastAPI is a modern Python web framework...", "language": "Hindi"}}' | jq .data
```

<details>
<summary>Example response (shortened)</summary>

```json
{
  "status": "success",
  "output": { "text": "FastAPI एक आधुनिक Python फ्रेमवर्क है ..." },
  "steps": [
    { "node_id": "build_prompt", "type": "prompt_template", "status": "success", "duration_ms": 0.3 },
    { "node_id": "summarise", "type": "llm", "status": "success", "duration_ms": 1787.5,
      "meta": { "provider": "openai", "model": "gpt-4o-mini", "prompt_tokens": 57, "completion_tokens": 39, "cached": false } },
    { "node_id": "translate", "type": "llm", "status": "success", "duration_ms": 1760.7 }
  ],
  "duration_ms": 3548.9
}
```
</details>

## API

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/register`, `/api/v1/login` | Create an account / log in (JWT) |
| `GET` | `/api/v1/nodes`, `/api/v1/providers` | Node types with param schemas; configured LLM providers |
| `POST` | `/api/v1/workflows/validate` | Check a workflow without saving it; returns the run order |
| `POST` `GET` `PATCH` `DELETE` | `/api/v1/workflows[/{id}]` | Manage your workflows |
| `POST` | `/api/v1/workflows/{id}/run` | Run with `{"input": {...}}` and get the full trace |
| `GET` | `/api/v1/workflows/{id}/executions` | Past runs |
| `POST` `GET` `PATCH` `DELETE` | `/api/v1/components[/{id}]` | Saved node configurations |

Interactive docs: **http://localhost:8000/docs**

## Development

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q                      # 28 tests, no services or keys needed

docker compose up -d mongodb redis
uvicorn app.main:app --reload  # uses MONGODB_URL / REDIS_URL from .env
```

```
app/
├── api/v1/      # routes: auth, workflows, components, meta
├── core/        # settings, MongoDB, Redis cache, JWT/bcrypt, error envelope
├── engine/      # graph checks + topological order, executor with trace
├── llm/         # one async client for OpenAI, Groq, Mistral, Ollama
├── nodes/       # node types and their typed params
├── schemas/     # request/response models
├── services/    # business logic, ownership checks
└── static/      # web UI (plain HTML/CSS/JS)
tests/           # graph, nodes, API (auth, ownership, runs)
```

## Security notes

- No endpoint accepts code: workflows only reference registered node types, and unknown fields are rejected.
- Templates support `{name}` and `{a.b}` dictionary lookups only, so there's no attribute access like `{x.__class__}`.
- User regexes run with a 1-second timeout.
- Every read, write and run is scoped to the owner, and a malformed or foreign id returns 404.
- Passwords are hashed with bcrypt, and tokens are signed JWTs with an expiry.

## License

[MIT](LICENSE)
