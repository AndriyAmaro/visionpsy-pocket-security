"""
Calibração do limiar do detector de golpe: grid search no dataset sintético (holdout).
Roda só o score_texto (rápido, sem VLM) nos 75 screenshots, acha o limiar que maximiza F1.
Salva limiar calibrado em results/limiar_golpe.json — congela antes da demo (anti-vazamento).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from golpe_harness import score_texto
from pii_harness import ocr_palavras
from preprocess import preprocessar
import cv2

DATASET = os.path.join(os.path.dirname(__file__), "..", "dataset", "golpes")
RESULTS = os.path.join(os.path.dirname(__file__), "..", "results")


def main():
    with open(os.path.join(DATASET, "ground_truth.json")) as f:
        gt = json.load(f)
    dados = []
    for g in gt:
        path = os.path.join(DATASET, g["arquivo"])
        proc = preprocessar(path, "/tmp/calib_proc.png")
        palavras = ocr_palavras(proc)
        texto = " ".join(p["texto"] for p in palavras)
        st = score_texto(texto)
        dados.append({"arquivo": g["arquivo"], "rotulo": g["rotulo"], "score": st["score"]})
        print(f"{g['arquivo']} {g['rotulo']} score={st['score']:.3f}", flush=True)

    # grid search limiar 0.05..0.95 maximizando F1 (golpe = positivo)
    melhor = {"limiar": 0.5, "f1": 0}
    for limiar in [x / 100 for x in range(5, 96, 5)]:
        tp = sum(1 for d in dados if d["rotulo"] == "golpe" and d["score"] >= limiar)
        fp = sum(1 for d in dados if d["rotulo"] == "legitimo" and d["score"] >= limiar)
        fn = sum(1 for d in dados if d["rotulo"] == "golpe" and d["score"] < limiar)
        prec = tp / (tp + fp) if tp + fp else 0
        rec = tp / (tp + fn) if tp + fn else 0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
        if f1 > melhor["f1"]:
            melhor = {"limiar": limiar, "f1": round(f1, 4), "prec": round(prec, 4), "rec": round(rec, 4), "tp": tp, "fp": fp, "fn": fn}
    print(f"\nMelhor limiar (texto puro): {melhor}")

    # distribuições
    golpes = sorted(d["score"] for d in dados if d["rotulo"] == "golpe")
    legit = sorted(d["score"] for d in dados if d["rotulo"] == "legitimo")
    print(f"Scores golpes: min={golpes[0]:.3f} max={golpes[-1]:.3f}")
    print(f"Scores legítimos: min={legit[0]:.3f} max={legit[-1]:.3f}")

    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, "limiar_golpe.json"), "w") as f:
        json.dump({"melhor_limiar_texto": melhor, "dados": dados}, f, ensure_ascii=False, indent=2)
    print(f"Salvo em results/limiar_golpe.json")


if __name__ == "__main__":
    main()
