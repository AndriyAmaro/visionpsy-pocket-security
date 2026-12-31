"""
Avaliação do detector de golpe nos 195 screenshots sintéticos (13 tipos × 15).
Métrica: acurácia por classe (golpe vs legítimo), precisão/recall de "golpe_provavel",
falsos positivos em legítimos (custo alto), "nao_sei" taxa.
"""
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from golpe_harness import detectar_golpe

DATASET = os.path.join(os.path.dirname(__file__), "..", "dataset", "golpes")
RESULTS = os.path.join(os.path.dirname(__file__), "..", "results")


def main():
    n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 195
    with open(os.path.join(DATASET, "ground_truth.json")) as f:
        gt = json.load(f)[:n]
    resultados = []
    t0 = time.time()
    for i, g in enumerate(gt):
        r = detectar_golpe(os.path.join(DATASET, g["arquivo"]))
        esperado = g["rotulo"]  # "golpe" ou "legitimo"
        # golpe detectado = nível suspeito ou golpe_provavel (ambos bloqueiam o clique)
        # legítimo correto = ok (suspeito em legítimo é falso alarme leve)
        if esperado == "golpe":
            correto = r["nivel"] in ("suspeito", "golpe_provavel")
        else:
            correto = r["nivel"] == "ok"
        resultados.append({
            "arquivo": g["arquivo"], "tipo": g["tipo"], "esperado": esperado,
            "nivel": r["nivel"], "score": r["score"], "correto": correto,
            "latencia_s": r["latencia_s"],
        })
        print(f"[{i+1}/{len(gt)}] {g['arquivo']} esp={esperado} nivel={r['nivel']} score={r['score']} {'✓' if correto else '✗'}", flush=True)

    golpes = [r for r in resultados if r["esperado"] == "golpe"]
    legitimos = [r for r in resultados if r["esperado"] == "legitimo"]
    # TP = golpe detectado (suspeito ou golpe_provavel); FP = legítimo marcado suspeito+
    tp = sum(1 for r in golpes if r["nivel"] in ("suspeito", "golpe_provavel"))
    fn = len(golpes) - tp
    fp = sum(1 for r in legitimos if r["nivel"] in ("suspeito", "golpe_provavel"))
    tn = len(legitimos) - fp
    # também reporta quantos foram golpe_provavel (nível máximo)
    gp = sum(1 for r in golpes if r["nivel"] == "golpe_provavel")
    precisao = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    acuracia = (tp + tn) / len(resultados)
    scores = [r["score"] for r in resultados]
    print(f"\n=== RESULTADO detector de golpe (n={len(resultados)}) ===")
    print(f"Acurácia: {acuracia:.3f}  Precisão(detectou): {precisao:.3f}  Recall(detectou): {recall:.3f}")
    print(f"TP={tp} FN={fn} FP={fp} TN={tn}  (golpe_provavel: {gp}/{len(golpes)})")
    print(f"Score média±desvio: {statistics.mean(scores):.3f}±{statistics.stdev(scores) if len(scores)>1 else 0:.3f}")
    print(f"Tempo: {time.time()-t0:.1f}s ({(time.time()-t0)/len(resultados):.1f}s/img)")
    print("\nFalsos positivos (legítimo marcado como golpe):")
    for r in legitimos:
        if r["nivel"] == "golpe_provavel":
            print(f"  FP: {r['arquivo']} score={r['score']}")
    print("Falsos negativos (golpe não detectado):")
    for r in golpes:
        if r["nivel"] != "golpe_provavel":
            print(f"  FN: {r['arquivo']} ({r['tipo']}) nivel={r['nivel']} score={r['score']}")

    os.makedirs(RESULTS, exist_ok=True)
    out = {"n": len(resultados), "acuracia": round(acuracia, 4), "precisao": round(precisao, 4),
           "recall": round(recall, 4), "tp": tp, "fn": fn, "fp": fp, "tn": tn, "resultados": resultados}
    with open(os.path.join(RESULTS, f"eval_golpes_{int(time.time())}.json"), "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
