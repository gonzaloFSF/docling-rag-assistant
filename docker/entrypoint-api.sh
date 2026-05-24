#!/usr/bin/env bash

set -euo pipefail

RUN_PIPELINE_ON_START="${RUN_PIPELINE_ON_START:-true}"
RESET_INDEX_ON_START="${RESET_INDEX_ON_START:-false}"

is_truthy() {
  case "${1,,}" in
    1|true|yes|on) return 0 ;;
    *) return 1 ;;
  esac
}

if is_truthy "${RUN_PIPELINE_ON_START}"; then
  if is_truthy "${RESET_INDEX_ON_START}"; then
    echo ">>> RESET_INDEX_ON_START enabled; forcing RAG index reset for this startup."
    # Keep both spellings to maximize compatibility with Dynaconf env parsing.
    export DYNACONF_PIPELINE__RAG__RESET_INDEX=true
    export PIPELINE__RAG__RESET_INDEX=true
  fi

  echo ">>> Running conversion pipeline..."
  python -m src.pipeline.conversion.main

  echo ">>> Running RAG indexing pipeline..."
  python -m src.pipeline.rag.main
else
  echo ">>> RUN_PIPELINE_ON_START=false; skipping conversion and RAG indexing."
fi

echo ">>> Starting chat deploy service..."
exec python -m src.pipeline.deploy.main
