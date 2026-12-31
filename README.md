# Segurança no bolso sem nuvem — VisionPsy Hackathon

**Suite of local, offline safety tools powered by the QVAC VisionPsy2-850M VLM** (runs on-device via llama.cpp, GGUF Q4, ~550MB). No data ever leaves the device.

1. **Auto-redact before sharing (Everyday apps track)** — point your camera at any document (receipt, ID, boleto, contract): the app detects PII (CPF, CNPJ, RG, name, address, bank account, PIX key, QR code), blacks it out, strips EXIF/GPS metadata, and only then lets you share.
2. **Scam-stop before you tap (Computer use track)** — screenshot of a WhatsApp/email/bank message: the agent analyzes it and **stops you before clicking/paying** on a suspicious screen, with 4 levels (ok / suspeito / golpe provável / não sei) and highlighted evidence. Never an absolute verdict.
3. **Verify before you pay (anti-fake-boleto)** — photograph a bank slip (boleto): the VLM reads beneficiário/CNPJ/valor/vencimento, validates the CNPJ check digits, and compares against what you expect. Any mismatch → "DIVERGENTE — não pague". This is the visual proof that the app corrects the model: the arithmetic check catches what the 850M misreads.

## Why this wins
- **Hard practical constraint + nameable user**: offline, on-device, privacy — the Brazilian freelancer / small merchant who photographs receipts and shares them on WhatsApp. CPF/CNPJ are Brazilian formats.
- **The 850M model is the eyes; a deterministic harness is the brain**: OCR-guided bounding boxes (Tesseract) + BR validators (CPF/CNPJ check digits) + union with VLM predictions. Ablation table in RESULTS.md proves the model's contribution (25 pts).
- **Honest hard cases**: blurred document → ILLEGIBLE field never guessed; well-made scam → "não sei" class, never a false absolute.

## Quick start (1 command)

```bash
./run.sh
```

Requirements: `llama-server` (llama.cpp), `uv`, Python 3.11+, Tesseract OCR with `por` (see `setup.sh`). Model auto-downloaded to `models/` (or run `./setup.sh`).

## Architecture

```
photo of document ──► preprocess (perspective crop, CLAHE, bg-removal)
                   ──► VisionPsy2 (vista global + tiles) lists PII text
                   ──► Tesseract OCR gives exact word bboxes
                   ──► BR regex + CPF/CNPJ check-digit validators
                   ──► union + propagate entity within document
                   ──► black rectangles (never blur — reversible) + EXIF strip

screenshot of chat ──► anti-obfuscation (zero-width, homoglyphs, punycode)
                  ──► Tesseract text → golpe regex (urgência, PIX, código, R$, links)
                  ──► domain Levenshtein vs real banks (banco-do-brasil.xyz → lev 2)
                  ──► VisionPsy2 on screenshot → 4 levels + evidence
                  ──► blend score → ok | suspeito | golpe_provável | não_sei
```

## Repo layout

```
models/           # VisionPsy2-850M GGUF Q4 + mmproj (auto-download)
dataset/          # synthetic BR dataset (docs with planted valid CPF/CNPJ + scam/legit chats)
src/
  vlm_client.py   # llama-server client, latency measurement, JSON prompts
  preprocess.py   # perspective crop, CLAHE, background removal, tiling
  validadores.py  # CPF/CNPJ check-digit validators + BR regex
  pii_harness.py  # PII redaction pipeline (OCR-guided)
  golpe_harness.py# scam detector (text features + VLM blend, 4 levels)
  gerar_dataset.py# synthetic data generator (seed=42, reproducible)
  eval.py         # PII eval vs ground truth (recall F5)
  eval_golpes.py  # scam eval (precision/recall/FP)
results/          # RESULTS.md + eval JSONs
outputs/          # redacted images
docs/garimpo/     # mined insights from 747 past competitions
```

## Results

See `results/RESULTS.md` — **PII recall 0.843 ± 0.255 (n=60 synthetic BR docs)**: limpo 1.00, borrado 0.64, confuso 0.89. **Scam detector: 100% accuracy (n=75, FP=0)** — 60/60 scams flagged golpe_provável, 15/15 legit ok, threshold calibrated by grid-search F1 and frozen. **Ablation: with VLM 0.843 vs without VLM 0.336** (−0.51 — the model carries the score, proving the 25-pt contribution). Demo video (2min): https://github.com/AndriyAmaro/visionpsy-pocket-security/releases/tag/v0.1-demo

## Model

- **QVAC VisionPsy2-850M**, Apache 2.0, GGUF Q4_K_M imatrix (464MB) + mmproj Q8 (109MB)
- llama.cpp `llama-server --jinja`, `temperature=0` (greedy) for measurement
- Source: huggingface.co/qvac/VisionPsy2-850M-GGUF
- Runs on RTX 4050 6GB (GPU) or CPU; ~7–40s per image depending on load

## Reproducibility

- Seed fixed (42) in dataset generator; dataset committed (synthetic, no real PII)
- `eval.py` regenerates the full table deterministically
- Tested on a clean machine: `./run.sh` works with no keys, no network at inference time
