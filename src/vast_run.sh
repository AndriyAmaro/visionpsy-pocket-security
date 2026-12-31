#!/bin/bash
# Orquestra treino QLoRA na Vast.ai: cria instância, sobe pacote, treina, baixa adapter, destrói.
# Teto: $0.60/h. Uso: VAST_API_KEY=... bash src/vast_run.sh <offer_id>
set -e
OFFER=${1:-62972810}
ROOT=/home/andri-amaro/Dev/visionpsy-build
export VAST_API_KEY=$(cat ~/.vast_api_key)

echo "=== 1. Criar instância (oferta $OFFER) ==="
vastai create instance $OFFER \
  --image pytorch/pytorch:2.9.1-cuda12.8-devel-ubuntu24.04 \
  --disk 80 \
  --env HF_TOKEN="" \
  --label visionpsy-lora 2>&1 | tail -3

INSTANCE=$(vastai show instances 2>/dev/null | grep visionpsy-lora | awk '{print $1}' | head -1)
echo "Instância: $INSTANCE"
sleep 20
vastai start instance $INSTANCE 2>&1 | tail -1
sleep 30

echo "=== 2. Subir pacote de treino ==="
vastai copy $ROOT/src/train_lora.py $INSTANCE:/root/train_lora.py
vastai copy $ROOT/dataset/treino_borrado $INSTANCE:/root/treino_borrado 2>&1 | tail -1

echo "=== 3. Instalar deps e treinar ==="
vastai execute $INSTANCE "pip install -q transformers>=5.9 trl peft datasets accelerate bitsandbytes 2>&1 | tail -2 && cd /root && python3 train_lora.py 2>&1 | tail -40" 

echo "=== 4. Baixar adapter ==="
vastai copy $INSTANCE:/root/adapter_out $ROOT/adapter_out 2>&1 | tail -1

echo "=== 5. Destruir máquina e reportar custo ==="
vastai destroy instance $INSTANCE 2>&1 | tail -1
vastai show instances 2>&1 | grep -i visionpsy || echo "instância destruída"
echo "CUSTO: ver 'vastai show history' — teto $0.60/h"
