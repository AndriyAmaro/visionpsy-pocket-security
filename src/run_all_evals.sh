#!/bin/bash
# Roda todos os evals em sequência (usa o mesmo llama-server na 8080).
set -e
cd "$(dirname "$0")/.."
DEPS="--with opencv-python-headless --with numpy --with pillow"

echo "=== EVAL 1: PII completo v2 (60 docs) ==="
uv run $DEPS python3 src/eval.py --n 60

echo "=== EVAL 2: golpes v3 (75, limiar calibrado 0.5) ==="
uv run $DEPS python3 src/eval_golpes.py --n 75

echo "=== EVAL 3: ablation sem_vlm (só regex+OCR, 60 docs) ==="
uv run $DEPS python3 src/eval.py --n 60 --ablacao sem_vlm

echo "=== EVAL 4: ablation sem_regex (só VLM, 60 docs) ==="
uv run $DEPS python3 src/eval.py --n 60 --ablacao sem_regex

echo "=== Gera RESULTS.md ==="
uv run $DEPS python3 src/gerar_results.py

echo "TODOS OS EVALS COMPLETOS"
