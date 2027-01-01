# Pocket Security, No Cloud — Writeup (VisionPsy Hackathon)

**Project:** Segurança no bolso sem nuvem ("Pocket security, no cloud")
**Repo:** https://github.com/AndriyAmaro/visionpsy-pocket-security
**Demo video (2 min):** https://github.com/AndriyAmaro/visionpsy-pocket-security/releases/tag/v0.1-demo
**Model:** QVAC VisionPsy2-850M, served locally via llama.cpp (GGUF Q4_K_M imatrix + mmproj Q8, ~550 MB), `temperature=0`. 100% offline at inference — no API keys, no cloud, no account.

## The problem

The Brazilian freelancer / small merchant (`feirante`, `autônomo`) lives two risks daily:
1. They photograph a receipt / ID / bank slip and send it on WhatsApp — leaking CPF, CNPJ, address, bank account, PIX key, QR, and the photo's GPS EXIF.
2. They receive PIX scam messages every day ("urgent block in 24h", fake bank domains, fake support) and one tap can cost the day's revenue.

Privacy is non-negotiable here because the data is their CPF. So the whole suite runs **on-device**: the document never leaves the phone (LGPD by default).

## What it does (3 pillars, one model)

1. **Auto-redact before sharing (Everyday).** Photo of any document → VLM lists PII text → Tesseract OCR gives exact word bboxes → BR regex + CPF/CNPJ module-11 check-digit validators confirm → solid black rectangles (never blur) + EXIF/GPS stripped.
2. **Scam-stop before you tap (Computer-use).** Screenshot of a chat/bank message → anti-obfuscation (zero-width, homoglyphs, punycode) → OCR → deterministic scam features (urgency, PIX/code requests, lookalike domains via Levenshtein vs real banks, suspicious TLDs, entropy) blended with the VLM's reading → 4 levels: `ok / suspeito / golpe_provável / não_sei` with highlighted evidence. Never an absolute verdict; abstention (`não_sei`) is calibrated.
3. **Verify bank slip before paying.** Photo of a boleto → VLM reads beneficiary/CNPJ/amount/due date → CNPJ check-digit validated → compared against the expected values → mismatch = "DIVERGENTE — não pague".

Architecture: **the VLM is the eyes; the deterministic harness is the brain.** Every redaction/block has an auditable trail (JSON logs with evidence per decision).

## Measured results (all n declared, all regenerable via `./run.sh`)

| Pillar | Metric | Result | n |
|:--|:--|:--|:--:|
| PII redaction | recall by regime (base → +LoRA) | **0.843 → 0.922 ± 0.215** (limpo 1.00 · borrado 0.6375→**0.8675** · confuso 0.90); base re-validated at n=90 with contracts (0.833, §1d) · redaction FP 109→24 after type-validation filter (§1c) | 60 docs (+90 validation) |
| Scam detector | accuracy / FP | **1.000 / FP=0** (195/195 scams; **45/45 adversarial obfuscated** zero-width/homoglyph/punycode; score margin 0.18 between classes) | 240 prints (16 types × 15) |
| Boleto check | verdict accuracy | **1.000** (30/30 adulterated → DIVERGENTE incl. 15 tampered only in the 47-digit barcode line caught by FEBRABAN module-11 check digits; 15/15 legit → OK) | 45 boletos |
| Model contribution (ablation) | recall with vs without VLM | **0.922 vs 0.336** → the model+LoRA carries **+0.59** | 60 docs |
| Latency (RTX 4050 6 GB) | per pillar | golpe 3.9±0.7s · boleto 6.1s · PII doc 100.7±38.7s (n=3 majority vote + TTA) | `results/LATENCIA.md` |

- **LoRA (the declared improvement of the submission week 11–17/01):** light QLoRA (r=16, α=32, 44 MB adapter) trained on **Vast.ai** RTX 4090 on 300 synthetic blurred pairs (same degradation distribution as the test set, seed fixed). Pre-registered criterion (blurred recall up, clean/confused not down, redaction FP not up) **passed**. Total compute cost **US$ 2.74**, all instances destroyed. Full log in `docs/TREINO_VAST.md`.
- Dataset is **100% synthetic** (valid check-digit CPFs/CNPJs generated algorithmically, seed=42). No real personal data anywhere — this also answers the privacy objection head-on.

## Reproduce in one command

```bash
git clone https://github.com/AndriyAmaro/visionpsy-pocket-security.git && cd visionpsy-pocket-security
./setup.sh   # downloads the model (~550MB) + PT tesseract — the only step that uses the network
./run.sh     # starts local llama-server and runs the 3 pillars + evals (offline)
```

## Hard cases, honestly

- **Blurred document:** base VLM recall drops to 0.64 on blurred docs; the LoRA lifted it to 0.87, and illegible fields are emitted as `ILLEGIBLE` (never guessed), with the CPF check-digit validator correcting what the VLM still misses. Remaining misses are listed field-by-field in `results/RESULTS.md` §1.
- **Well-crafted scam:** falls into `não_sei` (calibrated abstention) — never an absolute verdict. Thresholds were grid-searched on the training split and frozen before the final eval (anti-leakage).
- **1 legit bank message out of 45** was abstained as `não_sei` instead of `ok` — it does not block (blocking FP = 0); listed in `results/RESULTS.md` §2.

## Limits, stated plainly

- Synthetic dataset (valid-digit CPFs/CNPJs); real-world recall may differ. Thresholds were calibrated on the synthetic split.
- The 850M model still errs on heavy blur; the harness (regex + check-digit + OCR-guided bboxes) compensates part of it.
- Measured on a shared RTX 4050 6 GB laptop GPU and a Vast RTX 4090; on a flagship Android phone via llama.cpp mobile, expect roughly 2–4× the 4050 time per image (honest extrapolation in `results/LATENCIA.md` — not measured on a physical phone in this environment).
- PII latency (~100 s/doc) is high because of n=3 majority voting + TTA — the price of precision; single-pass is ~⅓ of that.

## Community Reach

Public post with real testers (BR security/golpe communities — r/golpes, WhatsApp/Telegram groups), anonymized screenshots only: see `docs/COMMUNITY_REACH_POST.md`. Metrics logged for the judges (community prizes reward real use, not just signups): number of testers, % who came back / gave feedback, links to the public post — recorded in this repo's issues/Discussions after posting (docs/PLANO_JANELA.md).

---
Built by Andri Amaro with the help of an AI coding agent. Apache 2.0.
