# Texto da submissão — VisionPsy Hackathon (DoraHacks)

## Descrição curta (EN)
**"Pocket security, no cloud"** — a suite of on-device safety tools powered by the QVAC VisionPsy2-850M VLM running locally via llama.cpp (GGUF Q4, ~550MB). Two apps:
1. **Auto-redact before sharing**: photograph any document (receipt, ID, boleto, contract) → the app detects PII (CPF, CNPJ, RG, name, address, bank account, PIX key, QR) using the VLM + Tesseract OCR-guided bboxes + BR check-digit validators, blacks it out with solid rectangles, strips EXIF/GPS, and only then lets you share. Nothing leaves the phone.
2. **Scam-stop before you tap**: screenshot of a WhatsApp/email/bank message → the agent analyzes it and blocks you before clicking/paying on a suspicious screen. 4 levels (ok / suspeito / golpe_provável / não_sei) with highlighted evidence — never an absolute verdict.

Target user: the Brazilian freelancer / small merchant who photographs receipts and shares them on WhatsApp, and receives PIX scam messages daily. Privacy is non-negotiable because the data is their CPF and phone number.

Built during the hackathon week (Jan 11–17, 2027). Reused: llama.cpp, Tesseract OCR, OpenCV. Built from scratch: the OCR-guided harness, BR validators, scam feature extractor, synthetic BR dataset.

## Pergunta 1 — Model setup
VisionPsy2-850M (QVAC), Apache 2.0. GGUF Q4_K_M imatrix (464MB) + mmproj Q8 (109MB) from huggingface.co/qvac/VisionPsy2-850M-GGUF. Served with `llama-server --jinja --n-gpu-layers 99 --ctx-size 4096` (llama.cpp). Inference: `temperature=0` (greedy) for measurement, `max_tokens` 500–600, image as base64 data-URL in `/v1/chat/completions`. Hardware: RTX 4050 6GB (also tested CPU-only). Prompts fixed and short, in `src/vlm_client.py`; JSON-only output parsed with fallback regex. Latency measured per call (~7–40s depending on GPU load). No cloud, no API keys at inference.

## Pergunta 2 — Where are the results
`results/RESULTS.md` + JSON evals in `results/`.
- PII redaction: recall mean **0.808 ± 0.260 (n=60 synthetic BR docs)** — limpo 0.958, borrado 0.618, confuso 0.850. Ablations: with/without VLM, with/without regex (table in RESULTS.md).
- Scam detector: recall **1.000 (60/60 scams detected)**, precision vs 15 legit (see RESULTS.md for FP after calibration), 4-level output, threshold calibrated by grid-search F1 on the synthetic set and frozen before eval.
- Every number regenerable: `./run.sh` → `src/eval.py` / `src/eval_golpes.py`. Dataset synthetic (seed=42), no real PII.

## Pergunta 3 — One hard case for Research
**Blurred document where the VLM misreads the CPF but the check-digit validator saves it** — and the inverse: a well-crafted scam screenshot that the model classifies as `não_sei` (honest abstention) instead of a confident wrong answer. We'd like Research to look at calibrated abstention in small on-device VLMs: when should an 850M say "I don't know" vs guess? Our harness routes low-confidence cases to the deterministic layer, but the model's own confidence signal (`"abstain": true` in its JSON) is still noisy — improving that would directly raise the hard-case score.

## Links
- Repo: github.com/<user>/visionpsy-build (public)
- Video: ≤2min, hook ≤15s, live demo of both apps, 1 hard case, ablation table, RESULTS.md on screen
- Community Reach: link to public post with third-party testers (BR fintech/security communities)
