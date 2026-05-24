# Docling RAG Assistant

Proof of concept for an enterprise-style **document RAG assistant** using:

- **Docling** for PDF/document parsing
- **Milvus Lite** as local vector database
- **FastAPI + WebSocket** for the backend
- **OpenAI-compatible LLM API** for answer generation
- **React + nginx** for the web UI

The goal is to convert technical documents into structured artifacts, index them for semantic retrieval, and answer user questions with source-aware context.

---

## Architecture

```mermaid
flowchart LR
  A[PDF documents] --> B[Docling conversion]
  B --> C[Structured JSON artifacts]
  C --> D[Chunking + metadata]
  D --> E[Embeddings]
  E --> F[Milvus Lite vector store]
  F --> G[FastAPI RAG service]
  G --> H[LLM response]
  I[React UI + nginx gateway] --> G
```

Pipeline:

```text
PDFs
→ Docling JSON artifacts
→ chunks + metadata
→ embeddings
→ Milvus Lite
→ FastAPI/WebSocket chat
→ answer with retrieved context
```

---

## Requirements

You need:

- Docker Engine
- Docker Compose v2
- An OpenAI API key, or another compatible provider key if you change the LLM configuration

The API key is read from:

```bash
OPENAI_API_KEY
```

---

## Configuration

Main configuration file:

```text
src/config/config.yml
```

Relevant RAG configuration:

```yaml
EMBEDDINGS_MODEL_PATH: "ibm-granite/granite-embedding-278m-multilingual"
DB_URI: "src/pipeline/rag/artifacts/vectorstore.db"
RESET_INDEX: true
INDEX_TYPE: "AUTOINDEX"
AUTO_ID: true
ENABLE_DYNAMIC_FIELD: true
SOURCES:
  - "src/pipeline/conversion/artifacts/raspberrypi.json"
  - "src/pipeline/conversion/artifacts/rds-gsg.json"
```

The `SOURCES` list points to Docling JSON artifacts generated during the conversion step.

---

## Quick Start

Run all commands from the repository root.

### 1. Set your API key

```bash
export OPENAI_API_KEY=sk-...
```

Alternatively, create a `.env` file inside the `docker/` folder:

```bash
OPENAI_API_KEY=sk-...
```

---

### 2. Build the images

```bash
docker compose -f docker/docker-compose.yml build
```

---

### 3. Start the application

```bash
docker compose -f docker/docker-compose.yml up -d
```

By default, the `api` container runs the full startup flow:

```text
conversion → rag indexing → deploy API
```

This means it will:

1. Convert the configured sample documents with Docling.
2. Build or rebuild the RAG vector database.
3. Start the FastAPI/WebSocket service.

The first startup can take several minutes because the embedding model may need to be downloaded.

---

### 4. Open the UI

Open:

```text
http://localhost:8080
```

Useful routes:

```text
http://localhost:8080/docs
http://localhost:8080/redoc
http://localhost:8080/openapi.json
```

---

## Startup Behavior

The startup behavior can be controlled with environment variables:

| Variable                  |  Default | Effect                                                       |
| ------------------------- | -------: | ------------------------------------------------------------ |
| `RUN_PIPELINE_ON_START` | `true` | Runs `conversion → rag indexing` before starting the API. |
| `RESET_INDEX_ON_START`  | `true` | Rebuilds the vector index during startup pipeline execution. |

Default behavior:

```text
conversion → rag indexing with reset → deploy API
```

This is the recommended behavior for the first run or when documents/configuration changed.

---

## Reusing an Existing RAG Index

After the first successful run, the conversion artifacts and Milvus Lite vector database are stored in Docker volumes.

If you only want to restart the API without rebuilding the RAG index, run:

```bash
RUN_PIPELINE_ON_START=false RESET_INDEX_ON_START=true \
docker compose -f docker/docker-compose.yml up -d --force-recreate api
```

This skips:

```text
conversion → rag indexing
```

and starts only the deploy/API service.

When `RUN_PIPELINE_ON_START=false`, the existing RAG index is reused.

---

## Persistent Data

Docker Compose uses named volumes for generated artifacts:

```text
conversion_artifacts
milvus_database
```

They persist across container restarts.

To remove generated artifacts and start completely from scratch:

```bash
docker compose -f docker/docker-compose.yml down -v
```

Then rebuild and start again:

```bash
docker compose -f docker/docker-compose.yml build
docker compose -f docker/docker-compose.yml up -d
```

---

## Docker Targets

The Dockerfile defines three build targets:

| Target      | Purpose                                      |
| ----------- | -------------------------------------------- |
| `web`     | Builds the React frontend                    |
| `api`     | Builds the FastAPI / RAG backend             |
| `gateway` | Builds nginx with the frontend and API proxy |

Docker Compose builds:

- `api` using the `api` target
- `gateway` using the `gateway` target

The `gateway` target depends on the `web` build because it copies the frontend bundle into nginx.

---

## Application Examples

### Device image view

![Device example](images/device_picture.png)

### Operating conditions view

![Operating conditions example](images/get_operative_coditions.png)

### MySQL guidance example

![When to choose MySQL example](images/when_choose_mysql.png)

---

## Repository Layout

```text
src/pipeline/conversion/   PDF → Docling JSON artifacts
src/pipeline/rag/          JSON → chunks → embeddings → Milvus
src/pipeline/deploy/       FastAPI/WebSocket startup
src/services/chat/         Chat and RAG orchestration
frontend/                  React UI
docker/                    Dockerfile, Compose and nginx config
images/                    README screenshots
data/samples/              Safe sample documents
```

---

## Security Notes

Do not commit:

- API keys
- `.env` files
- private PDFs
- customer documents
- generated vector databases
- local IDE configuration
- internal URLs or tokens

Only safe sample documents should be kept under:

```text
data/samples/
```

---

## Project Status

This is a proof of concept, not a production system.

It demonstrates the main building blocks of an enterprise RAG architecture:

- document ingestion
- structured parsing
- chunking
- embeddings
- vector search
- retrieval-augmented generation
- source-aware answers
- FastAPI/WebSocket serving
- Dockerized deployment
