# bilibili-rag-backend

New FastAPI backend skeleton for the bilibili-rag migration.

## Requirements

- Python 3.12
- uv

## Install

```powershell
uv sync
```

## Run

```powershell
uv run uvicorn app.main:app --reload
```

The health check is available at:

```text
GET /health
```

Expected response:

```json
{"status": "healthy"}
```

## Layout

```text
app/
  api/           HTTP routes and API composition
  chunking/      Text chunking interfaces and implementations
  config/        Runtime settings
  connectors/    Platform connectors, such as Bilibili
  db/            Database setup and repositories
  domain/        Shared domain models
  embeddings/    Embedding provider interfaces and implementations
  llm/           LLM provider interfaces and implementations
  processors/    Content processing pipeline components
  services/      Business orchestration services
  vectorstores/  Vector database interfaces and implementations
  workers/       Background worker entry points
```

