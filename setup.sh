#!/bin/bash
# Setup completo: baixa modelo + tesseract PT. Roda uma vez.
set -e
cd "$(dirname "$0")"

echo "=== 1. Modelo VisionPsy2-850M GGUF ==="
mkdir -p models
if [ ! -f models/VisionPsy2-850M-q4_k_m-imat.gguf ]; then
  echo "Baixando modelo (464MB)..."
  curl -L --retry 10 --retry-delay 10 -C - -o models/VisionPsy2-850M-q4_k_m-imat.gguf \
    "https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/main/VisionPsy2-850M-q4_k_m-imat.gguf"
fi
if [ ! -f models/mmproj-VisionPsy2-850M-q8.gguf ]; then
  echo "Baixando mmproj (109MB)..."
  curl -L --retry 10 --retry-delay 10 -C - -o models/mmproj-VisionPsy2-850M-q8.gguf \
    "https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/main/mmproj-VisionPsy2-850M-q8.gguf"
fi
echo "Modelo OK: $(du -sh models/ | cut -f1)"

echo ""
echo "=== 2. Tesseract OCR + português ==="
if ! tesseract --list-langs 2>/dev/null | grep -q "^por$"; then
  TESSUSER=~/.local/share/tessdata_full
  mkdir -p "$TESSUSER"
  ln -sf /usr/share/tesseract-ocr/5/tessdata/configs "$TESSUSER/configs" 2>/dev/null || true
  ln -sf /usr/share/tesseract-ocr/5/tessdata/eng.traineddata "$TESSUSER/eng.traineddata" 2>/dev/null || true
  ln -sf /usr/share/tesseract-ocr/5/tessdata/osd.traineddata "$TESSUSER/osd.traineddata" 2>/dev/null || true
  if [ ! -f "$TESSUSER/por.traineddata" ]; then
    curl -sL -o "$TESSUSER/por.traineddata" "https://github.com/tesseract-ocr/tessdata_fast/raw/main/por.traineddata"
  fi
  echo "por.traineddata instalado em $TESSUSER"
else
  echo "Tesseract PT já disponível"
fi

echo ""
echo "=== 3. Dependências Python (via uv) ==="
uv run --with opencv-python-headless --with numpy --with pillow python3 -c "import cv2, numpy, PIL; print('deps OK')"

echo ""
echo "Setup completo. Rode ./run.sh para a demo."
