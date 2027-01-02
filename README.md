<div align="center">

# Segurança no bolso sem nuvem

### VisionPsy2-850M on-device: tarja de PII antes de compartilhar, para antes de clicar em golpe, confere boleto antes de pagar

[![Vídeo demo 2min](https://img.shields.io/badge/demo-vídeo_2min-ff0000?logo=youtube)](https://github.com/AndriyAmaro/visionpsy-pocket-security/releases/tag/v0.1-demo)
[![Repo](https://img.shields.io/badge/repo-GitHub-181717?logo=github)](https://github.com/AndriyAmaro/visionpsy-pocket-security)
[![Modelo](https://img.shields.io/badge/model-QVAC_VisionPsy2--850M-7c3aed)](https://huggingface.co/qvac/VisionPsy2-850M)
[![Offline](https://img.shields.io/badge/inference-100%25_local/offline-22c55e)](#arquitetura)
[![CI](https://github.com/AndriyAmaro/visionpsy-pocket-security/actions/workflows/ci.yml/badge.svg)](https://github.com/AndriyAmaro/visionpsy-pocket-security/actions/workflows/ci.yml)
[![Testes: 8 CPU-only](https://img.shields.io/badge/testes-8_CPU--only_(CI)-23784a)](tests/)
[![PT-BR](https://img.shields.io/badge/dominio-PT--BR_(CPF/CNPJ/PIX)-009c3b)](#)
[![Licença](https://img.shields.io/badge/license-Apache_2.0-555)](LICENSE)

**[▶ Demo vídeo (2 min)](https://github.com/AndriyAmaro/visionpsy-pocket-security/releases/tag/v0.1-demo)** &nbsp;|&nbsp;
**[Resultados com n](results/RESULTS.md)** &nbsp;|&nbsp;
**[Writeup EN](docs/WRITEUP.md)** &nbsp;|&nbsp;
**[Para o júri](#o-que-o-júri-pediu-e-onde-está)** &nbsp;|&nbsp;
**[Rode em 1 comando](#rode-você-mesmo)**

> **Quem usa:** o feirante/autônomo brasileiro que tira foto de comprovante e manda no WhatsApp, e recebe golpe de PIX falso todo dia.
> **Restrição dura:** roda 100% offline no aparelho (llama.cpp, GGUF Q4, ~550MB). Sem nuvem, sem chave, sem conta. O CPF nunca sai do aparelho — LGPD por padrão.

</div>

<br>

**O que faz, em grandes números** (todo número com denominador — n sempre declarado):

<table>
  <tr><td align="right"><b>100%</b></td><td>detecção de golpe com <b>FP=0</b> em <b>n=270</b> prints (210 golpes em 14 tipos incl. 3 adversarial ofuscados + QR falso, 60 legítimos; adversarial 45/45, qr_falso 15/15, qr_legitimo 15/15; margem de score 0.18 entre classes) — <a href="results/RESULTS.md#2-detector-golpe-computer-use">RESULTS.md §2</a></td></tr>
  <tr><td align="right"><b>0.922</b></td><td>recall de tarja de PII com LoRA (±0.215, n=60 docs sintéticos BR), vs 0.843 base; <b>FP de tarja (over-redaction) 109→24</b> após filtro de validação por tipo (fail-closed) — <a href="results/RESULTS.md#1c-filtro-over-redaction--critério-pré-registrado-e-resultado">§1c</a></td></tr>
  <tr><td align="right"><b>0.64→0.87</b></td><td>recall no regime <b>borrado</b> (o caso difícil) após LoRA leve na Vast.ai: 0.6375→0.8675, critério pré-registrado, custo <b>US$ 2.74</b>, máquinas destruídas — melhoria declarada da janela 11–17/01 (<a href="results/RESULTS.md#1-tarja-pii--recall-por-regime-everyday">§1</a>, <a href="docs/TREINO_VAST.md">docs/TREINO_VAST.md</a>)</td></tr>
  <tr><td align="right"><b>+0.59</b></td><td>contribuição medida do VisionPsy2 (ablação): recall 0.922 com VLM vs 0.336 só regex+OCR (n=60) — prova dos 25 pontos (<a href="results/RESULTS.md#3-ablacao--contribuição-do-visionpsy2-25-pts">§3</a>)</td></tr>
  <tr><td align="right"><b>100%</b></td><td>veredito correto em boleto (n=45: 30/30 adulterados → "DIVERGENTE — não pague" incl. 15 adulterados só no código de barras pegos pelo DV FEBRABAN, 15/15 legítimos → OK) — <a href="results/RESULTS.md#6-boleto">RESULTS.md §6</a></td></tr>
  <tr><td align="right"><b>4–6s</b></td><td>por print de golpe / foto de boleto na RTX 4050 6GB; tarja PII ~101s/doc (voto majoritário n=3 + TTA — o preço da precisão); média±desvio por pilar em <a href="results/LATENCIA.md">results/LATENCIA.md</a></td></tr>
  <tr><td align="right"><b>0</b></td><td>servidores, chaves de API ou bytes na nuvem na inferência — modelo ~550MB roda local via llama.cpp</td></tr>
  <tr><td align="right"><b>US$ 2.74</b></td><td>custo total do treino (Vast.ai RTX 4090, teto US$ 0.60/h respeitado, instâncias destruídas após uso)</td></tr>
</table>

Dataset 100% sintético (seed=42), sem dado real de ninguém. Todas as métricas regeneráveis por `./run.sh`.

## Rode você mesmo (1 comando, máquina limpa)

```bash
git clone https://github.com/AndriyAmaro/visionpsy-pocket-security.git && cd visionpsy-pocket-security
./setup.sh        # baixa modelo (~550MB) + tesseract PT — única etapa que usa rede
./run.sh          # demo dos 3 pilares ao vivo + avaliação completa (offline)
./run.sh demo     # só a demo rápida (~2 min), sem evals — para ver o produto primeiro
```

Requisitos: `llama-server` (llama.cpp), `uv`, Python 3.11+, tesseract. Sem chave de API. Resultados em `results/`.

**Saída esperada no `./run.sh demo`** (confere em ~2 min): PII imprime JSON com `pii: [{tipo, texto, bbox}]` e salva a imagem tarjada em `outputs/*_tarjado.jpg`; golpe imprime `"nivel": "golpe_provavel"` no `pix_000.png` e `"nivel": "ok"` no `legitimo_000.png`; boleto imprime `"veredito"` (OK/DIVERGENTE). A avaliação completa (`./run.sh`) regenera `results/` com os números da tabela acima (n=90 PII + n=270 golpes + n=45 boletos).

## Arquitetura

```
foto do documento ─► preprocess (perspective crop, CLAHE, bg-removal)
                 ─► VisionPsy2 (vista global + voto majoritário n=3 + TTA binarizado)
                 ─► Tesseract OCR dá bbox exato de cada palavra
                 ─► regex BR + validadores (CPF/CNPJ dígito módulo 11)
                 ─► união + propagação de entidade no documento
                 ─► tarja retângulo preto sólido (nunca blur) + strip EXIF/GPS

print de conversa ─► anti-ofuscação (zero-width, homóglifos, punycode)
                 ─► OCR → regex de golpe (urgência, PIX, código falso, taxa) + URL léxica + Levenshtein vs bancos
                 ─► VisionPsy2 no print → 4 níveis (ok / suspeito / golpe_provável / não_sei) + evidências
                 ─► blend calibrado (limiar por grid-search F1, congelado antes do eval — anti-vazamento)

foto de boleto ─► VisionPsy2 lê beneficiário/CNPJ/valor/vencimento
             ─► valida dígito CNPJ → compara valor lido com esperado → divergência = "não pague"
```

O VLM é os olhos; o harness determinístico é o cérebro que decide e para. Cada tarja/clique tem trilha auditável.

## O que o júri pediu, e onde está

| Critério da rubric (VisionPsy /100) | Onde está a prova |
|:--|:--|
| **Conclusão da tarefa (40)** | 3 pilares end-to-end: vídeo 0:15–1:45, `./run.sh`, imagens tarjadas em `outputs/` |
| **Contribuição do VisionPsy2 (25)** | Ablação lado a lado: completo+LoRA <b>0.922</b> vs sem VLM <b>0.336</b> (n=60) → <a href="results/RESULTS.md#3-ablacao--contribuição-do-visionpsy2-25-pts">RESULTS.md §3</a> |
| **Reprodutibilidade (20)** | `./setup.sh && ./run.sh` em clone limpo; seed=42; <a href="results/RESULTS.md#5-reprodutibilidade">RESULTS.md §5</a>; JSONs brutos em `results/*.json` |
| **Casos difíceis (10)** | Borrado → campo ilegível sai `ILLEGIBLE` (nunca chutado) + validador corrige; golpe bem feito → classe `não_sei`; lista de erros com n em <a href="results/RESULTS.md#4-caso-dificil-oficial">§4</a> e <a href="results/RESULTS.md#1-tarja-pii--recall-por-regime-everyday">§1</a> |
| **Clareza da demo (5)** | <a href="https://github.com/AndriyAmaro/visionpsy-pocket-security/releases/tag/v0.1-demo">Vídeo 2 min</a>: hook ≤15s, 3 pilares ao vivo, 1 caso difícil, números na tela |
| **Melhoria da janela 11–17/01** | LoRA na Vast: borrado 0.6375→0.8675, critério pré-registrado, antes/depois lado a lado em <a href="results/RESULTS.md#1-tarja-pii--recall-por-regime-everyday">§1</a> + <a href="docs/TREINO_VAST.md">docs/TREINO_VAST.md</a>; filmagem da integração dentro da janela |

## Caso difícil honesto (o júri premia quem mostra a falha e o conserto)

- **Documento borrado:** recall base caía para 0.64; o LoRA subiu para 0.87 <i>sem derrubar limpo (1.00) nem confuso (0.90) e sem subir falso positivo de tarja</i> — critério pré-registrado antes de treinar. O que ainda erra está listado campo a campo em <a href="results/RESULTS.md#1-tarja-pii--recall-por-regime-everyday">RESULTS.md §1</a> (15 primeiros erros, com nome do campo). Campo ilegível sai como `ILLEGIBLE`, nunca chutado.
- **Golpe bem feito:** cai na classe `não_sei` — nunca veredito absoluto. Limiar calibrado por grid-search F1 no dataset de treino e congelado antes do eval final.

## Limites, declarados plainamente

- Dataset é 100% sintético (CPF/CNPJ gerados com dígito válido por algoritmo, seed=42). Recall no mundo real pode diferir; limiares foram calibrados no sintético.
- O modelo 850M ainda erra em borrado muito forte — o harness (regex + validador de dígito + OCR-guided) compensa parte, e o que sobra está na lista de erros, não escondido.
- Medimos em RTX 4050 6GB (notebook compartilhado) e RTX 4090 (Vast, treino). Em celular Android via llama.cpp mobile a latência é maior — declarado como estimativa em <a href="results/LATENCIA.md">results/LATENCIA.md</a>, não medido em aparelho físico neste ambiente.
- LoRA treinado em dado sintético gerado a partir dos comprovantes limpos (mesma distribuição de dégradation do teste) — sem dado pessoal real, sem nuvem no produto final.

## Estrutura do repo

```
models/            # GGUF Q4 + mmproj (setup.sh baixa do HF)
dataset/           # sintético BR (docs_pii 90 + golpes 270 + boletos 45 + treino_borrado 300), seed=42
src/
  vlm_client.py    # cliente llama-server, prompts JSON
  preprocess.py    # crop/CLAHE/bg-removal/tiling
  validadores.py   # CPF/CNPJ dígito verificador + regex BR
  pii_harness.py   # pilar 1: tarja PII (OCR-guided + voto majoritário)
  golpe_harness.py # pilar 2: detector de golpe (texto + VLM blend, 4 níveis)
  boleto_check.py  # pilar 3: confere boleto antes de pagar
  eval.py / eval_golpes.py / eval_hf.py  # evals (llama.cpp e HF+LoRA)
  medir_latencia.py# pilar de latência por pilar → results/LATENCIA.md
  train_manual.py  # treino QLoRA (rodou na Vast)
  gerar_dataset.py / gerar_dataset_treino.py  # dataset sintético
  gerar_video.py   # gera o vídeo demo
  gerar_results.py # regenera RESULTS.md
tests/             # 7 testes CPU-only dos validadores (rodam em CI, sem GPU)
run.sh / setup.sh  # 1 comando: instala e roda tudo
results/RESULTS.md # todos os números com n, média±desvio, ablação, erros
docs/              # TREINO_VAST.md, SUBMISSAO.md, COMMUNITY_REACH_POST.md, ROTEIRO_VIDEO.md, garimpo/
```

## Disclosure

Built by Andri Amaro with the help of an AI coding agent, for the VisionPsy Hackathon (DoraHacks). 100% offline inference, synthetic dataset only, no real personal data anywhere. License: Apache 2.0.

</div>
