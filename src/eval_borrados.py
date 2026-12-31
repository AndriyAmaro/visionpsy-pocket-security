import sys, json, os, statistics
sys.path.insert(0, os.path.dirname(__file__))
from pii_harness import detectar_pii, normalizar

DATASET = os.path.join(os.path.dirname(__file__), "..", "dataset", "docs_pii")
gt = json.load(open(os.path.join(DATASET, "ground_truth.json")))
borrados = [g for g in gt if g["regime"] == "borrado"]
recalls = []
for i, g in enumerate(borrados):
    r = detectar_pii(os.path.join(DATASET, g["arquivo"]), None)
    textos = {normalizar(p["texto"]) for p in r["pii"]}
    acertos = 0
    for gp in g["pii"]:
        gn = normalizar(gp["valor"])
        if gn and len(gn) >= 3 and any(gn in t or t in gn for t in textos):
            acertos += 1
    rec = acertos / len(g["pii"])
    recalls.append(rec)
    print(f"[{i+1}/20] {g['arquivo']} recall={rec:.2f} lat={r['latencia_total_s']}s", flush=True)
print(f"\nBORRADO: {statistics.mean(recalls):.3f} ± {statistics.stdev(recalls):.3f} (n={len(recalls)})")
