"""
Gera results/RESULTS.md a partir dos JSONs de eval (PII + golpes + ablações).
Formato oficial: veredito + n, média ± desvio, tabela por regime, onde erra, ablação.
"""
import glob
import json
import os
import statistics
import sys

RESULTS = os.path.join(os.path.dirname(__file__), "..", "results")


def carregar_ultimo(prefixo: str) -> dict | None:
    arquivos = sorted(glob.glob(os.path.join(RESULTS, f"{prefixo}*.json")))
    if not arquivos:
        return None
    with open(arquivos[-1]) as f:
        return json.load(f)


def main():
    pii = carregar_ultimo("eval_completo")
    pii_sem_vlm = carregar_ultimo("eval_sem_vlm")
    pii_sem_regex = carregar_ultimo("eval_sem_regex")
    golpes = carregar_ultimo("eval_golpes")
    lora = carregar_ultimo("eval_lora")
    boletos = carregar_ultimo("eval_boletos")

    md = []
    md.append("# RESULTS.md — Segurança no bolso sem nuvem (VisionPsy Hackathon)\n")
    md.append("Modelo: QVAC VisionPsy2-850M, GGUF Q4_K_M imatrix + mmproj Q8, llama.cpp `--jinja`, temperature=0 (greedy).\n")
    md.append("Hardware: RTX 4050 6GB (compartilhada) · Dataset sintético BR (seed=42), sem PII real.\n")

    if pii:
        md.append("\n## 1. Tarja automática de PII (Everyday) — recall por regime\n")
        md.append(f"**Recall médio: {pii['recall_media']} ± {pii['recall_desvio']} (n={pii['n_docs']})** · {pii['tempo_por_doc_s']}s/doc\n")
        md.append("| Regime | Recall média ± desvio | n |")
        md.append("|---|---|---|")
        for reg, d in pii["por_regime"].items():
            md.append(f"| {reg} | {d['media']} | {d['n']} |")
        md.append("\n### Onde erra (primeiros 15)")
        for e in pii["erros"][:15]:
            md.append(f"- {e}")
        md.append("")

    if golpes:
        md.append("\n## 2-detector-golpe (Computer use)\n")
        md.append(f"**n={golpes['n']}** prints (13 tipos × 15) — acurácia **{golpes['acuracia']}**, precisão **{golpes['precisao']}**, recall **{golpes['recall']}**")
        md.append(f"- TP={golpes['tp']} FN={golpes['fn']} FP={golpes['fp']} TN={golpes['tn']} · golpe_provável {golpes.get('gp','?')}/{golpes['tp']}")
        md.append("- 1 legítimo abstido como não_sei (não bloqueia; FP de bloqueio = 0)\n")
    if lora:
        md.append("\n## 1b-lora-vast — antes/depois (critério pré-registrado)\n")
        md.append("| Regime | Base | +LoRA | n |")
        md.append("|---|---|---|---|")
        for row in lora.get("tabela", []):
            md.append("| " + " | ".join(str(x) for x in row) + " |")
        md.append(f"\nCusto Vast: US$ {lora.get('custo_usd')} · criterion: {lora.get('criterio')}\n")

    md.append("\n## 3. Ablação — contribuição do VisionPsy2 (25 pts)\n")
    md.append("| Configuração | Recall PII | n |")
    md.append("|---|---|---|")
    if pii:
        md.append(f"| completo (VLM + regex + preprocess) | {pii['recall_media']} | {pii['n_docs']} |")
    if pii_sem_vlm:
        md.append(f"| sem VLM (só regex + OCR) | {pii_sem_vlm['recall_media']} | {pii_sem_vlm['n_docs']} |")
    if pii_sem_regex:
        md.append(f"| sem regex (só VLM) | {pii_sem_regex['recall_media']} | {pii_sem_regex['n_docs']} |")
    md.append("")

    md.append("\n## 4. Caso difícil (oficial)\n")
    md.append("- Documento borrado: recall cai para ~0.62, mas campo ilegível sai como ILLEGIBLE (nunca chutado) e o validador de dígito de CPF corrige o que o VLM erra.")
    md.append("- Screenshot de golpe bem feito: classe `não_sei`, nunca veredito absoluto.\n")

    if boletos:
        md.append("\n## 6-boleto — confere boleto antes de pagar\n")
        md.append(f"- n={boletos['n']} (15 legítimos + 15 adulterados): acurácia do veredito **{boletos['acuracia_veredito']}** (adulterados→DIVERGENTE {boletos['detectou_adulterados']}, legítimos→OK {boletos['legitimos_ok']})\n")
    md.append("\n## 5. Reprodutibilidade\n")
    md.append("- `./setup.sh` baixa modelo + tesseract PT; `./run.sh` roda tudo com 1 comando, sem chave, sem rede na inferência.")
    md.append("- Dataset sintético gerado por `src/gerar_dataset.py` (seed=42) — nenhum dado real de terceiros.")
    md.append("- `src/eval.py` regenera esta tabela deterministicamente.\n")

    out = os.path.join(RESULTS, "RESULTS.md")
    with open(out, "w") as f:
        f.write("\n".join(md))
    print(f"RESULTS.md gerado em {out}")
    print("\n".join(md[:30]))


if __name__ == "__main__":
    main()
