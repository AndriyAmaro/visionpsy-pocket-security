"""Valida só os 30 prints qr_* após a correção da regra do estágio QR."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from golpe_harness import detectar_golpe

D = os.path.join(os.path.dirname(__file__), "..", "dataset", "golpes")
gt = [g for g in json.load(open(os.path.join(D, "ground_truth.json"))) if g["arquivo"].startswith("qr_")]
ok = 0
for g in gt:
    r = detectar_golpe(os.path.join(D, g["arquivo"]))
    esperado_golpe = g["rotulo"] == "golpe"
    detectou = r["nivel"] in ("suspeito", "golpe_provavel")
    correto = detectou == esperado_golpe
    ok += correto
    print(f"{g['arquivo']} esp={g['rotulo']} nivel={r['nivel']} score={r['score']} qr={r.get('qr_detectados')} {'✓' if correto else '✗'}", flush=True)
print(f"\nQR: {ok}/{len(gt)} corretos")
