"""
Eval do pilar 3 (confere boleto antes de pagar) nos boletos sintéticos.
Métrica: acurácia do veredito — adulterado deve dar DIVERGENTE, legítimo deve dar OK.
Uso: uv run ... eval_boletos.py [--n 30]
"""
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from boleto_check import conferir_boleto

DATASET = os.path.join(os.path.dirname(__file__), "..", "dataset", "boletos")
RESULTS = os.path.join(os.path.dirname(__file__), "..", "results")


def main():
    n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 30
    gt = json.load(open(os.path.join(DATASET, "ground_truth.json")))[:n]
    resultados = []
    t0 = time.time()
    for i, g in enumerate(gt):
        path = os.path.join(DATASET, g["arquivo"])
        r = conferir_boleto(path, g["esperado"])
        esperado_veredito = "DIVERGENTE" if g["rotulo"] == "adulterado" else "OK"
        got = "DIVERGENTE" if r["veredito"].startswith("DIVERGENTE") else ("OK" if r["veredito"].startswith("OK") else "INCONCLUSIVO")
        correto = (got == esperado_veredito)
        resultados.append({
            "arquivo": g["arquivo"], "rotulo": g["rotulo"], "veredito": r["veredito"],
            "esperado_veredito": esperado_veredito, "correto": correto,
            "divergencias": [d["campo"] for d in r["divergencias"]],
            "latencia_s": r["latencia_s"],
        })
        print(f"[{i+1}/{len(gt)}] {g['arquivo']} rotulo={g['rotulo']} veredito={r['veredito'][:40]} {'✓' if correto else '✗'}", flush=True)

    acuracia = sum(1 for r in resultados if r["correto"]) / len(resultados)
    ad = [r for r in resultados if r["rotulo"] == "adulterado"]
    lg = [r for r in resultados if r["rotulo"] == "legitimo"]
    det_ad = sum(1 for r in ad if r["correto"]) / len(ad) if ad else 0
    det_lg = sum(1 for r in lg if r["correto"]) / len(lg) if lg else 0
    lats = [r["latencia_s"] for r in resultados]
    print(f"\n=== RESULTADO boleto (n={len(resultados)}) ===")
    print(f"Acurácia do veredito: {acuracia:.3f}  (adulterados detectados: {det_ad:.3f} · legítimos OK: {det_lg:.3f})")
    print(f"Latência média±desvio: {statistics.mean(lats):.2f}±{statistics.stdev(lats) if len(lats)>1 else 0:.2f}s")
    print(f"Tempo total: {time.time()-t0:.1f}s")
    print("\nErros:")
    for r in resultados:
        if not r["correto"]:
            print(f"  ✗ {r['arquivo']} rotulo={r['rotulo']} veredito={r['veredito'][:60]} div={r['divergencias']}")

    os.makedirs(RESULTS, exist_ok=True)
    out = {"n": len(resultados), "acuracia_veredito": round(acuracia, 4),
           "detectou_adulterados": round(det_ad, 4), "legitimos_ok": round(det_lg, 4),
           "latencia_media_s": round(statistics.mean(lats), 2), "resultados": resultados}
    with open(os.path.join(RESULTS, f"eval_boletos_{int(time.time())}.json"), "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"Salvo em results/eval_boletos_*.json")


if __name__ == "__main__":
    main()
