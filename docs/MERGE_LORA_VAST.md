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
# 4. clona o repo (vem adapter_out/ público) e roda o merge:
git clone --depth 1 https://github.com/AndriyAmaro/visionpsy-pocket-security /root/repo
cp -r /root/repo/adapter_out /root/adapter_out
# build CPU-only só pro llama-quantize (quantização é CPU; nvcc 12.0 do ubuntu 24.04 quebra com gcc 13 — não precisa de CUDA aqui):
cmake -S /root/llama.cpp -B /root/llama.cpp/build-cpu -G Ninja -DGGML_CUDA=OFF && cmake --build /root/llama.cpp/build-cpu --target llama-quantize -j 8
/root/venv/bin/python /root/repo/src/merge_lora_gguf.py   # baixa base HF, mergeia, converte f16 → llama-quantize Q4_K_M
# 5. baixa o GGUF de volta, re-eval LOCAL (RTX 4050) contra o critério do RESULTS §7, e publica no release:
scp -P <PORT> root@<HOST>:/root/VisionPsy2-850M-q4_k_m-LORA.gguf ./models/
# eval local: llama-server com o GGUF mergeado na 8080 + src/eval.py --n 60 (critério pré-registrado: recall≥0.90, limpo=1.00, borrado≥0.80, FP≤40)
gh release upload v0.2-lora models/VisionPsy2-850M-q4_k_m-LORA.gguf   # só se o critério passar
# 6. destrói
vastai destroy instances -y <INSTANCE_ID>
```

`src/merge_lora_gguf.py` está no repo (scp ele junto). O `setup.sh` passa a baixar também o GGUF com LoRA
(se existir no release), e o `run.sh` usa `--lora` não — usa o modelo mergeado direto na porta 8080.
