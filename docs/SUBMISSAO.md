# Texto da submissão — VisionPsy Hackathon (DoraHacks)

## Descrição curta (EN)
**"Pocket security, no cloud"** — a suite of on-device safety tools powered by the QVAC VisionPsy2-850M VLM running locally via llama.cpp (GGUF Q4, ~550MB). Two apps:
1. **Auto-redact before sharing**: photograph any document (receipt, ID, boleto, contract) → the app detects PII (CPF, CNPJ, RG, name, address, bank account, PIX key, QR) using the VLM + Tesseract OCR-guided bboxes + BR check-digit validators, blacks it out with solid rectangles, strips EXIF/GPS, and only then lets you share. Nothing leaves the phone.
2. **Scam-stop before you tap**: screenshot of a WhatsApp/email/bank message → the agent analyzes it and blocks you before clicking/paying on a suspicious screen. 4 levels (ok / suspeito / golpe_provável / não_sei) with highlighted evidence — never an absolute verdict.

Target user: the Brazilian freelancer / small merchant who photographs receipts and shares them on WhatsApp, and receives PIX scam messages daily. Privacy is non-negotiable because the data is their CPF and phone number.

Built during the hackathon week (Jan 11–17, 2027). Reused: llama.cpp, Tesseract OCR, OpenCV. Built from scratch: the OCR-guided harness, BR validators, scam feature extractor, synthetic BR dataset.

## Pergunta 1 — Model setup
VisionPsy2-850M (QVAC), Apache 2.0. GGUF Q4_K_M imatrix (464MB) + mmproj Q8 (109MB) from huggingface.co/qvac/VisionPsy2-850M-GGUF. Served with `llama-server --jinja --n-gpu-layers 99 --ctx-size 4096` (llama.cpp). Inference: `temperature=0` (greedy) for measurement, `max_tokens` 500–600, image as base64 data-URL in `/v1/chat/completions`. Hardware: RTX 4050 6GB (also tested CPU-only). Prompts fixed and short, in `src/vlm_client.py`; JSON-only output parsed with fallback regex. Latency measured per pillar on RTX 4050 6GB (results/LATENCIA.md): scam print ~3.9±0.7s, boleto ~6.1±6.2s, PII doc ~100.7±38.7s (majority vote n=3 + TTA — the price of precision; single-pass ~1/3 of that). No cloud, no API keys at inference.

## Pergunta 2 — Where are the results
`results/RESULTS.md` + JSON evals in `results/` + `docs/TREINO_VAST.md` (LoRA antes/depois).
- PII redaction: base **0.843 ± 0.255 → +LoRA 0.922 ± 0.215 (n=60 synthetic BR docs)**: limpo 1.00, borrado 0.6375→**0.8675**, confuso 0.90. LoRA QLoRA r=16 trained on Vast.ai (RTX 4090, cost US$2.74, instances destroyed), criterion pre-registered, passed.
- Scam detector: **100% accuracy, FP=0 (n=270 prints: 210 scams across 14 types incl. 3 adversarial obfuscated + QR falso, 60 legit; adversarial 45/45, qr_falso 15/15, qr_legitimo 15/15)**, 4 levels, threshold calibrated by grid-search F1 and frozen.
- Ablation: with VLM+LoRA 0.922 vs without VLM 0.336 (n=60) — the model carries +0.59 recall (25-pt contribution proven).
- Boleto check: **100% verdict accuracy (n=45: 30/30 adulterated → DIVERGENTE incl. 15 tampered only in the barcode line caught by FEBRABAN check digits, 15/15 legit → OK)**. PII base re-validated at n=90 (with contracts) in RESULTS.md §1d.
- Every number regenerable: `./run.sh` → `src/eval.py` / `src/eval_golpes.py` / `src/eval_boletos.py` / `src/eval_hf.py`. Dataset synthetic (seed=42), no real PII.

## Pergunta 3 — One hard case for Research
**Blurred document where the base VLM misreads the CPF (borrado recall 0.64) — the LoRA lifted it to 0.87, and the check-digit validator catches what the model still misses.** The open question for Research: how far can a 44MB LoRA on an 850M on-device VLM push degradation robustness before it overfits the synthetic blur distribution? Our synthetic blur may not match real camera motion blur — we'd like a real-device degradation benchmark. Second hard case: a well-crafted scam that lands in `não_sei` — calibrated abstention in sub-1B VLMs is still noisy; when should an 850M say "I don't know" vs guess?

## Links
- Repo: https://github.com/AndriyAmaro/visionpsy-pocket-security (public)
- Video (2min): https://github.com/AndriyAmaro/visionpsy-pocket-security/releases/tag/v0.1-demo
- Results: `results/RESULTS.md` in the repo
- Community Reach: link to public post with third-party testers (BR fintech/security communities) — docs/COMMUNITY_REACH_POST.md
