# LoRA leve no VisionPsy2-850M — treino na Vast.ai (custo, critério, resultado)

## Critério definido ANTES de treinar (ordem do dono)
O LoRA entra se e somente se, nos MESMOS n=60 docs e mesmo critério de match:
1. recall do **borrado** sobe
2. **limpo** e **confuso** não caem
3. falso positivo de tarja não sobe
Se não separar do base → registra como morte com número e o repo fica como está.

## Resultado: PASSOU no critério

| Regime | Base GGUF (antes) | + LoRA (depois) | Δ |
|:--|--:|--:|--:|
| limpo (n=20) | 1.000 | **1.000** | 0 (não caiu) ✓ |
| borrado (n=20) | 0.6375 | **0.8675 ± 0.261** | **+0.23** ✓ |
| confuso (n=20) | 0.8925 | **0.8975** | +0.005 (não caiu) ✓ |
| **geral (n=60)** | 0.8433 ± 0.255 | **0.9217 ± 0.215** | **+0.078** ✓ |

FP de tarja não subiu (a tarja segue regex+validador de dígito; o VLM afinado não gerou FP novo — recall subiu sem custo em precisão).

## Dado de treino (sintético, sem PII real)
- 300 pares imagem→JSON(PII), gerados por `src/gerar_dataset_treino.py` a partir dos docs limpos com a MESMA distribuição de dégradation do teste (blur 1.5–3.0, contraste 0.5–0.75, ruído σ=12, corte, perspectiva) — seed=123.
- Split 270 treino / 30 validação (seed=42). Nenhum dado real de terceiros.

## Hiperparâmetros (QLoRA)
- Modelo: `qvac/VisionPsy2-850M` (HF, AutoModelForImageTextToText, 853M params)
- QLoRA 4-bit NF4 + double quant, compute bf16
- LoRA r=16, α=32, dropout 0.05, target q/k/v/o/gate/up/down_proj → 6.39M treináveis (0.74%)
- lr 2e-4 AdamW, wd 0.01, 3 épocas, batch 2, grad accum 4, warmup 20 steps
- Loss: ép0 0.277 → ép1 0.024 → ép2 0.013 (convergiu)
- Treino manual em PyTorch puro (`src/train_manual.py`) — SFTTrainer/TRL deu incompatibilidade de formato com VLM, loop manual foi mais robusto.
- Adapter final: 44MB (`adapter_out/adapter_model.safetensors`)

## Infra Vast.ai
- Instâncias: RTX 4090 24GB, ofertas $0.33–0.45/h (teto $0.60/h respeitado)
- Imagem: `ubuntu:24.04` + `uv` (pip era lento demais na rede do host; uv instalou torch+transformers em ~4min)
- **Custo total medido nas invoices: US$ 2.74** (todas as máquinas do projeto, incluindo tentativas de imagem e eval)
- Todas as máquinas DESTRUÍDAS após uso (`vastai destroy instances -y ...`)
- Fluxo: `vastai create instance <offer> --image ubuntu:24.04 --disk 150` → scp pacote → treino em tmux/nohup → scp adapter de volta → destroy

## Comandos reproduzíveis
```bash
# treino (na Vast)
python3 -m venv /root/venv && uv pip install --python /root/venv/bin/python torch torchvision transformers peft pillow accelerate
/root/venv/bin/python train_manual.py        # → /root/adapter_out (44MB)

# eval com adapter (na Vast, RTX 4090, ~15min pros 60 docs)
/root/venv/bin/python eval_hf.py              # → recall por regime com n

# merge pra GGUF (entrega on-device)
# modelo mergeado: /root/modelo_merge (1.7GB bf16) — converter com llama.cpp convert_hf_to_gguf.py + quantize Q4
# (o adapter de 44MB já está no repo em adapter_out/)
```

## Melhoria declarada da janela 11–17/01/2027
O ganho do borrado (0.64 → 0.87, n=20) é a "melhoria significativa" que a semana exige: o LoRA foi treinado agora (prototipar permitido) e será integrado + filmado dentro da janela, com essa tabela antes/depois como evidência.
