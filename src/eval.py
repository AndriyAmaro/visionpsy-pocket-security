"""
Avaliação oficial do harness PII nos docs sintéticos.
Métrica: recall de PII por documento (F5 — recall pesa 5x) + FP (tarjas em coisa que não é PII).
Compara com ground_truth.json: cada PII do GT tem tipo+valor; casamos por texto normalizado.

Uso: uv run ... eval.py [--n 60] [--ablacao sem_vlm|sem_regex|sem_preproc]
Gera results/RESULTS.md com tabela, média±desvio, onde erra.
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from pii_harness import detectar_pii, normalizar
from validadores import encontrar_pii_regex

DATASET = os.path.join(os.path.dirname(__file__), "..", "dataset", "docs_pii")
RESULTS = os.path.join(os.path.dirname(__file__), "..", "results")


def carregar_gt():
    with open(os.path.join(DATASET, "ground_truth.json")) as f:
        return json.load(f)


def avaliar_doc(arquivo: str, gt: dict, ablacao: str = None) -> dict:
    path = os.path.join(DATASET, arquivo)
    usar_vlm = ablacao != "sem_vlm"
    r = detectar_pii(path, None, usar_vlm=usar_vlm)  # sem salvar imagem
    pii = r["pii"]
    if ablacao == "sem_regex":
        pii = [p for p in pii if p["origem"] != "regex"]
    textos_detectados = {normalizar(p["texto"]) for p in pii}
    gt_pii = gt.get("pii", [])
    gt_norm = {normalizar(g["valor"]) for g in gt_pii if normalizar(g["valor"]) and len(normalizar(g["valor"])) >= 3}
    acertos = 0
    detalhes = []
    for g in gt_pii:
        gn = normalizar(g["valor"])
        # match parcial: um contém o outro (OCR pode cortar)
        match = any(gn in td or td in gn for td in textos_detectados) if gn and len(gn) >= 3 else False
        if match:
            acertos += 1
        detalhes.append({"esperado": g["valor"][:50], "tipo": g["tipo"], "achou": match})
    total = len(gt_pii)
    recall = acertos / total if total else 0
    # FP de tarja (over-redaction): detectado que não casa com nenhum PII do ground truth
    fps = []
    for p in pii:
        pn = normalizar(p["texto"])
        if pn and len(pn) >= 3 and not any(pn in g or g in pn for g in gt_norm):
            fps.append({"tipo": p["tipo"], "texto": p["texto"][:50], "origem": p.get("origem", "?")})
    return {
        "arquivo": arquivo,
        "regime": gt.get("regime"),
        "tipo_doc": gt.get("tipo_doc"),
        "total_pii": total,
        "acertos": acertos,
        "recall": round(recall, 3),
        "n_detectados": len(pii),
        "fp_tarja": len(fps),
        "fp_detalhes": fps,
        "latencia_s": r["latencia_total_s"],
        "detalhes": detalhes,
    }


def main():
    ablacao = None
    args = sys.argv[1:]
    if "--ablacao" in args:
        ablacao = args[args.index("--ablacao") + 1]
    n = 60
    if "--n" in args:
        n = int(args[args.index("--n") + 1])

    gt = carregar_gt()[:n]
    resultados = []
    t0 = time.time()
    for i, g in enumerate(gt):
        r = avaliar_doc(g["arquivo"], g, ablacao)
        resultados.append(r)
        print(f"[{i+1}/{len(gt)}] {g['arquivo']} recall={r['recall']} ({r['acertos']}/{r['total_pii']}) lat={r['latencia_s']}s", flush=True)

    # estatísticas
    recalls = [r["recall"] for r in resultados]
    import statistics
    media = statistics.mean(recalls)
    desvio = statistics.stdev(recalls) if len(recalls) > 1 else 0
    por_regime = {}
    for r in resultados:
        por_regime.setdefault(r["regime"], []).append(r["recall"])

    total_s = time.time() - t0
    print(f"\n=== RESULTADO ablacao={ablacao or 'completo'} ===")
    print(f"Recall médio: {media:.3f} ± {desvio:.3f} (n={len(recalls)})")
    for reg, rs in por_regime.items():
        print(f"  {reg}: {statistics.mean(rs):.3f} ± {statistics.stdev(rs) if len(rs)>1 else 0:.3f} (n={len(rs)})")
    print(f"Tempo total: {total_s:.1f}s ({total_s/len(recalls):.1f}s/doc)")

    # erros (onde erra) + FP de tarja (over-redaction)
    erros = []
    fps = []
    for r in resultados:
        for d in r["detalhes"]:
            if not d["achou"]:
                erros.append(f"{r['arquivo']} ({r['regime']}): NAO achou {d['tipo']}='{d['esperado']}'")
        for f in r.get("fp_detalhes", []):
            fps.append(f"{r['arquivo']} ({r['regime']}): tarjou FP {f['tipo']}='{f['texto']}' [{f['origem']}]")
    print(f"\nErros de recall ({len(erros)}):")
    for e in erros[:20]:
        print(f"  {e}")
    print(f"\nFP de tarja / over-redaction ({len(fps)}):")
    for e in fps[:20]:
        print(f"  {e}")

    # salvar
    os.makedirs(RESULTS, exist_ok=True)
    out = {
        "ablacao": ablacao or "completo",
        "n_docs": len(recalls),
        "recall_media": round(media, 4),
        "recall_desvio": round(desvio, 4),
        "por_regime": {k: {"media": round(statistics.mean(v), 4), "n": len(v)} for k, v in por_regime.items()},
        "tempo_total_s": round(total_s, 1),
        "tempo_por_doc_s": round(total_s / len(recalls), 2),
        "erros": erros,
        "fp_tarja_total": len(fps),
        "fp_tarja_detalhes": fps,
        "resultados": resultados,
    }
    nome = f"eval_{ablacao or 'completo'}_{int(time.time())}.json"
    with open(os.path.join(RESULTS, nome), "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\nSalvo em results/{nome}")


if __name__ == "__main__":
    main()
