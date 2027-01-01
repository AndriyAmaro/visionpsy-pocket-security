# Merge do LoRA no GGUF — Vast.ai (reprodutibilidade do 0.922 em 1 comando)

Objetivo: publicar `VisionPsy2-850M-q4_k_m-imat-LORA.gguf` (base + LoRA mergeado, Q4) no release do GitHub,
para que `./setup.sh && ./run.sh` em clone limpo reproduza o **0.922** (não só o 0.843 base).

## Fluxo (RTX 4090, ~20 min, custo ~US$ 1-2, teto $0.60/h, destruir após uso)

```bash
export VAST_API_KEY=$(cat ~/.config/vastai/vast_api_key)
# 1. oferta barata 4090
vastai search offers 'cuda_version>=12.0 gpu_name=RTX_4090 reliability>0.98' --limit 20
# 2. cria instância ubuntu:24.04, disk 100
vastai create instance <OFFER_ID> --image ubuntu:24.04 --disk 100 --ssh
# 3. na máquina:
ssh -p <PORT> root@<HOST>
apt-get update -qq && apt-get install -y -qq git curl python3-venv
python3 -m venv /root/venv && /root/venv/bin/pip install -q uv
uv pip install --python /root/venv/bin/python torch transformers peft accelerate sentencepiece protobuf
# llama.cpp só pro convert:
git clone --depth 1 https://github.com/ggerganov/llama.cpp /root/llama.cpp
uv pip install --python /root/venv/bin/python -q -r /root/llama.cpp/requirements.txt
# 4. copia adapter do repo local (scp) e roda o merge:
scp -P <PORT> -r adapter_out/ root@<HOST>:/root/adapter_out
/root/venv/bin/python /root/merge_lora_gguf.py   # baixa base HF, mergeia, converte Q4_K_M
# 5. baixa o GGUF de volta e publica no release:
scp -P <PORT> root@<HOST>:/root/VisionPsy2-850M-q4_k_m-imat-LORA.gguf ./models/
gh release upload v0.2-lora models/VisionPsy2-850M-q4_k_m-imat-LORA.gguf
# 6. destrói
vastai destroy instances -y <INSTANCE_ID>
```

`src/merge_lora_gguf.py` está no repo (scp ele junto). O `setup.sh` passa a baixar também o GGUF com LoRA
(se existir no release), e o `run.sh` usa `--lora` não — usa o modelo mergeado direto na porta 8080.
