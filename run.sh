#!/bin/bash
# VisionPsy — "Segurança no bolso sem nuvem"
# ./run.sh        -> demo nos 3 pilares + avaliação completa (mais lenta)
# ./run.sh demo   -> só a demo rápida (~2 min), sem evals — ideal pro júri ver o produto primeiro
# Requisito: llama-server instalado, modelo em models/, Python com uv.
set -e
cd "$(dirname "$0")"
MODE="${1:-full}"

MODELS_DIR="models"
PORT=8080

echo "=== 1. Subindo VisionPsy2-850M local (llama.cpp) ==="
if curl -s http://127.0.0.1:$PORT/v1/models >/dev/null 2>&1; then
  echo "Servidor já está no ar na porta $PORT"
else
  llama-server \
    -m "$MODELS_DIR/VisionPsy2-850M-q4_k_m-imat.gguf" \
    --mmproj "$MODELS_DIR/mmproj-VisionPsy2-850M-q8.gguf" \
    --jinja --port $PORT --n-gpu-layers 99 --ctx-size 4096 &
  SERVER_PID=$!
  echo "Aguardando modelo carregar..."
  for i in $(seq 1 60); do
    if curl -s http://127.0.0.1:$PORT/v1/models >/dev/null 2>&1; then break; fi
    sleep 2
  done
  echo "Servidor no ar (PID $SERVER_PID)"
fi

echo ""
echo "=== 2. Demo PII: tarja automática em documento antes de compartilhar ==="
uv run --with opencv-python-headless --with numpy --with pillow python3 src/pii_harness.py dataset/docs_pii/limpo_001_comprovante.png outputs
uv run --with opencv-python-headless --with numpy --with pillow python3 src/pii_harness.py dataset/docs_pii/borrado_001_comprovante.png outputs
uv run --with opencv-python-headless --with numpy --with pillow python3 src/pii_harness.py dataset/docs_pii/confuso_001_comprovante.png outputs

echo ""
echo "=== 3. Demo anti-golpe: para antes de clicar em tela suspeita ==="
uv run --with opencv-python-headless --with numpy --with pillow python3 src/golpe_harness.py dataset/golpes/pix_000.png
uv run --with opencv-python-headless --with numpy --with pillow python3 src/golpe_harness.py dataset/golpes/legitimo_000.png

echo ""
echo "=== 3b. Demo konfer boleto: confere valor/CNPJ/vencimento antes de pagar ==="
uv run --with opencv-python-headless --with numpy --with pillow python3 src/boleto_check.py dataset/docs_pii/limpo_000_boleto.png --esperado-valor "R$ 150,00"

if [ "$MODE" != "demo" ]; then
  echo ""
  echo "=== 4. Avaliação completa (90 docs PII + 240 golpes + 45 boletos + latência) ==="
  uv run --with opencv-python-headless --with numpy --with pillow python3 src/eval.py --n 90
  uv run --with opencv-python-headless --with numpy --with pillow python3 src/eval_golpes.py --n 240
  uv run --with opencv-python-headless --with numpy --with pillow python3 src/eval_boletos.py --n 45
  uv run --with opencv-python-headless --with numpy --with pillow python3 src/medir_latencia.py
else
  echo ""
  echo "Modo demo: pulando evals. Para a avaliação completa: ./run.sh"
fi

echo ""
echo "Resultados em results/ e imagens tarjadas em outputs/"
