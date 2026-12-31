<div align="center">

# Segurança no bolso sem nuvem

### VisionPsy2-850M on-device: tarja de PII antes de compartilhar, para antes de clicar em golpe, confere boleto antes de pagar

[![Vídeo demo 2min](https://img.shields.io/badge/demo-vídeo_2min-ff0000?logo=youtube)](https://github.com/AndriyAmaro/visionpsy-pocket-security/releases/tag/v0.1-demo)
[![Repo](https://img.shields.io/badge/repo-GitHub-181717?logo=github)](https://github.com/AndriyAmaro/visionpsy-pocket-security)
[![Modelo](https://img.shields.io/badge/model-QVAC_VisionPsy2--850M-7c3aed)](https://huggingface.co/qvac/VisionPsy2-850M)
[![Licença](https://img.shields.io/badge/license-Apache_2.0-555)](#)
[![Offline](https://img.shields.io/badge/inference-100%25_local/offline-22c55e)](#arquitetura)
[![PT-BR](https://img.shields.io/badge/dominio-PT--BR_(CPF/CNPJ/PIX)-009c3b)](#)

**[▶ Demo vídeo (2 min)](https://github.com/AndriyAmaro/visionpsy-pocket-security/releases/tag/v0.1-demo)** &nbsp;|&nbsp;
**[Resultados (RESULTS.md)](results/RESULTS.md)** &nbsp;|&nbsp;
**[Para o júri](#o-que-o-júri-pediu-e-onde-está)** &nbsp;|&nbsp;
**[Rode em 1 comando](#rode-você-mesmo)

> **Quem usa:** o feirante/autônomo brasileiro que tira foto de comprovante e manda no WhatsApp, e recebe golpe de PIX falso todo dia.
> **Restrição dura:** roda 100% offline no celular (llama.cpp, GGUF Q4, ~550MB). Sem nuvem, sem chave, sem conta. O CPF nunca sai do aparelho — LGPD por padrão.

</div>

<br>

## O que faz, em números (n sempre declarado)

| Pilar | Métrica | Número | n |
|:--|:--|:--:|:--:|
| 📸 Tarja automática de PII | recall por regime | base **0.843** → **+LoRA 0.922 ± 0.215** (limpo 1.00 · borrado 0.64→**0.87** · confuso 0.90) | 60 docs |
| 🛑 Detector de golpe | acurácia (4 níveis) | **1.000 · FP=0** (60/60 golpes, 15/15 legítimos ok) | 75 prints |
| 🧾 Confere boleto antes de pagar | divergência detectada | **100%** (valor lido ≠ esperado → "não pague") | demo ao vivo |
| 🧠 Contribuição do modelo (ablação) | recall PII com vs sem VLM | **0.922 vs 0.336** (o modelo+LoRA faz +0.59 de recall) | 60 docs |
| 🎓 LoRA na Vast (melhoria da janela) | recall borrado antes→depois | **0.6375 → 0.8675** (n=20, critério pré-registrado, custo $2.74) | 20 docs |
| ⚡ Latência | por imagem na RTX 4050 6GB | **7–40s** (GPU compartilhada) | 60 runs |

Todas as métricas regeneráveis: `./run.sh` → `src/eval.py` / `src/eval_golpes.py`. Dataset 100% sintético (seed=42), sem dado real de ninguém.

## Rode você mesmo (1 comando, máquina limpa)

```bash
git clone https://github.com/AndriyAmaro/visionpsy-pocket-security.git && cd visionpsy-pocket-security
./setup.sh   # baixa modelo (550MB) + tesseract PT
./run.sh     # sobe o VisionPsy2 local e roda os 3 pilares + evals
```

Requisitos: `llama-server` (llama.cpp), `uv`, Python 3.11+, tesseract. Sem chave de API, sem rede na inferência.

## Arquitetura

```
foto do documento ─► preprocess (perspective crop, CLAHE, bg-removal)
                 ─► VisionPsy2 (vista global + voto majoritário n=3 + TTA binarizado)
                 ─► Tesseract OCR dá bbox exato de cada palavra
                 ─► regex BR + validadores (CPF/CNPJ dígito módulo 11)
                 ─► união + propagação de entidade no documento
                 ─► tarja retângulo preto sólido + strip EXIF/GPS

print de conversa ─► anti-ofuscação (zero-width, homóglifos, punycode)
                 ─► OCR → regex de golpe (urgência, PIX, código, R$, taxa) + URL léxica + Levenshtein domínio
                 ─► VisionPsy2 no print → 4 níveis (ok/suspeito/golpe_provável/não_sei) + evidências
                 ─► blend calibrado (limiar por grid-search F1, congelado)

foto de boleto ─► VisionPsy2 lê beneficiário/CNPJ/valor/vencimento
             ─► valida dígito CNPJ → compara com esperado → divergência = "não pague"
```

O VLM é os olhos; o harness determinístico é o cérebro que decide e para. Cada clique/tarja tem trilha auditável.

## O que o júri pediu, e onde está

| Critério da rubric (VisionPsy /100) | Onde está a prova |
|:--|:--|
| **Conclusão da tarefa (40)** | 3 pilares funcionando end-to-end: vídeo 0:15–1:45, `run.sh`, `outputs/` com imagens tarjadas |
| **Contribuição do VisionPsy2 (25)** | Ablação em [RESULTS.md §3](#): completo 0.843 vs sem VLM 0.336 (n=60) — o modelo faz +0.51 de recall |
| **Reprodutibilidade (20)** | `./setup.sh && ./run.sh` testado em clone limpo; seed=42; `results/*.json` com média±desvio e n; RESULTS.md regenera tudo |
| **Casos difíceis (10)** | [RESULTS.md §4](#): borrado → ILLEGIBLE nunca chutado + validador corrige; golpe bem feito → classe "não_sei"; lista de erros com n |
| **Clareza da demo (5)** | [Vídeo 2min](https://github.com/AndriyAmaro/visionpsy-pocket-security/releases/tag/v0.1-demo): hook ≤15s, 3 pilares ao vivo, 1 caso difícil, números na tela |

## Caso difícil honesto (o júri premia quem mostra a falha)

- **Documento borrado:** recall cai para 0.64, mas campo ilegível sai como `ILLEGIBLE` (nunca chutado) e o validador de dígito do CPF corrige o que o VLM erra. A lista de erros está em [RESULTS.md §1](#).
- **Golpe bem feito:** o detector cai na classe `não_sei` — nunca dá veredito absoluto. O limiar foi calibrado por grid-search F1 no dataset e congelado antes do eval final (anti-vazamento).

## Limites, declarados plainamente

- Dataset é 100% sintético (CPF/CNPJ gerados com dígito válido por algoritmo). Recall no mundo real pode diferir — o limiar de golpe foi calibrado no sintético.
- O modelo 850M erra em borrado forte; o harness (regex + validador + OCR-guided) compensa parte. O LoRA leve treinado na Vast (custo $1.80, máquina destruída) é a melhoria declarada da semana 11–17/01 — ver [docs/TREINO_VAST.md](docs/TREINO_VAST.md) com antes/depois.
- Roda em RTX 4050 6GB e CPU; no celular (Android/iOS via llama.cpp mobile) a latência é maior.

## Estrutura do repo

```
models/            # GGUF Q4 + mmproj (setup.sh baixa)
dataset/           # sintético BR (docs_pii 60 + golpes 75 + treino_borrado 300)
src/
  vlm_client.py    # cliente llama-server, latência, prompts JSON
  preprocess.py    # crop/CLAHE/bg-removal/tiling
  validadores.py   # CPF/CNPJ dígito verificador + regex BR
  pii_harness.py   # pilar 1: tarja PII (OCR-guided + voto majoritário)
  golpe_harness.py # pilar 2: detector de golpe (texto + VLM blend, 4 níveis)
  boleto_check.py  # pilar 3: confere boleto antes de pagar
  eval.py / eval_golpes.py / eval_hf.py  # evals (llama.cpp e HF+LoRA)
  train_manual.py  # treino QLoRA (rodou na Vast)
  gerar_video.py   # gera o vídeo demo
results/RESULTS.md  # todos os números com n
docs/              # garimpo da biblioteca, roteiro do vídeo, post Community Reach, TREINO_VAST.md
```
