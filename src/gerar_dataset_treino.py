"""
Gera dataset de TREINO borrado sintético a partir dos geradores de docs limpos,
com a MESMA distribuição de dégradation do teste (gerar_dataset.degradar: blur 1.5-3.0,
contraste 0.5-0.75, ruído 12, corte, perspectiva). Sem dado real.

Saída: dataset/treino_borrado/ com imagens + train.jsonl no formato SFT:
{"messages": [{"role":"user","content":[{"type":"image","image":"..."},{"type":"text","text":PROMPT}]},
              {"role":"assistant","content": JSON com pii}]}
"""
import json
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from gerar_dataset import doc_comprovante, doc_cnh, doc_boleto, degradar, PASTA

random.seed(123)
np.random.seed(123)

N = 300  # pares de treino
OUT = os.path.join(PASTA, "treino_borrado")
os.makedirs(OUT, exist_ok=True)

PROMPT = """Você está vendo uma foto de documento brasileiro (pode estar borrada ou degradada). Liste TODOS os dados pessoais sensíveis (PII) que conseguir ler: nome completo, CPF, CNPJ, RG, endereço, telefone, email, conta bancária, chave PIX, data de nascimento.
Regras: transcreva SOMENTE o legível; se ilegível, ILLEGIBLE — nunca chute. Responda APENAS em JSON: {"pii": [{"tipo": "...", "texto": "..."}]}"""


def main():
    geradores = [doc_comprovante, doc_cnh, doc_boleto]
    train = []
    for i in range(N):
        gen = random.choice(geradores)
        img, gt = gen()
        # dégradation IGUAL ao teste (borrado) + variação extra
        img = degradar(img, "borrado")
        if random.random() > 0.4:
            import cv2
            w, h = img.size
            arr = np.array(img)
            skew = random.uniform(-40, 40)
            pts1 = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
            pts2 = np.float32([[skew, random.uniform(-15, 15)], [w + skew, random.uniform(-15, 15)], [w, h], [0, h]])
            M = cv2.getPerspectiveTransform(pts1, pts2)
            arr = cv2.warpPerspective(arr, M, (w, h), borderValue=(200, 200, 200))
            img = __import__("PIL.Image", fromlist=["Image"]).fromarray(arr)
        nome = f"treino_{i:04d}.png"
        img.save(os.path.join(OUT, nome))
        # resposta ground truth em JSON
        resp = {"pii": [{"tipo": p["tipo"], "texto": p["valor"]} for p in gt["pii"]]}
        train.append({
            "messages": [
                {"role": "user", "content": [
                    {"type": "image", "image": f"treino_borrado/{nome}"},
                    {"type": "text", "text": PROMPT},
                ]},
                {"role": "assistant", "content": json.dumps(resp, ensure_ascii=False)},
            ]
        })
        if (i + 1) % 50 == 0:
            print(f"{i+1}/{N} pares gerados", flush=True)
    with open(os.path.join(OUT, "train.jsonl"), "w") as f:
        for t in train:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    print(f"Dataset treino: {len(train)} pares em {OUT}")


if __name__ == "__main__":
    main()
