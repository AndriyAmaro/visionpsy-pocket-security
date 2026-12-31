"""
Eval do modelo HF + adapter LoRA direto no dataset de teste (60 docs).
Roda na Vast (GPU). Calcula recall por regime (limpo/borrado/confuso), média±desvio, n.
Usa o MESMO prompt e o MESMO critério de match do eval.py (llama.cpp).
"""
import json, os, re, statistics, sys, torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor
from peft import PeftModel

sys.path.insert(0, os.path.dirname(__file__))
from validadores import encontrar_pii_regex

BASE = "/root" if os.path.exists("/root/treino_borrado") else os.path.join(os.path.dirname(__file__), "..")
DATASET = os.path.join(BASE, "dataset", "docs_pii") if not os.path.exists("/root/dataset/docs_pii") else "/root/dataset/docs_pii"
GT = os.path.join(DATASET, "ground_truth.json")
ADAPTER = "/root/adapter_out" if os.path.exists("/root/adapter_out") else os.path.join(os.path.dirname(__file__), "..", "adapter_out")

PROMPT = """Você está vendo uma foto de documento brasileiro (pode estar borrada ou degradada). Liste TODOS os dados pessoais sensíveis (PII) que conseguir ler: nome completo, CPF, CNPJ, RG, endereço, telefone, email, conta bancária, chave PIX, data de nascimento.
Regras: transcreva SOMENTE o legível; se ilegível, ILLEGIBLE — nunca chute. Responda APENAS em JSON: {"pii": [{"tipo": "...", "texto": "..."}]}"""


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def main():
    print("Carregando modelo+adapter...", flush=True)
    model = AutoModelForImageTextToText.from_pretrained("qvac/VisionPsy2-850M", dtype=torch.bfloat16, device_map="auto")
    model = PeftModel.from_pretrained(model, ADAPTER)
    model.eval()
    proc = AutoProcessor.from_pretrained("qvac/VisionPsy2-850M")
    print("Modelo OK", flush=True)

    gt = json.load(open(GT))
    if "--borrado" in sys.argv:
        gt = [g for g in gt if g["regime"] == "borrado"]
    if "--n" in sys.argv:
        gt = gt[: int(sys.argv[sys.argv.index("--n") + 1])]

    por_regime = {}
    for i, g in enumerate(gt):
        img = Image.open(os.path.join(DATASET, g["arquivo"])).convert("RGB")
        conv = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": PROMPT}]}]
        text = proc.apply_chat_template(conv, tokenize=False, add_generation_prompt=True)
        enc = proc(images=[img], text=[text], return_tensors="pt").to(model.device)
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=600, do_sample=False, pad_token_id=proc.tokenizer.eos_token_id)
        resp = proc.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)
        # parse JSON
        try:
            js = json.loads(resp[resp.find("{"):resp.rfind("}") + 1])
            pii = [p.get("texto", "") for p in js.get("pii", [])]
        except Exception:
            pii = []
        # regex no texto da resposta (igual harness)
        for pr in encontrar_pii_regex(resp):
            pii.append(pr["valor"])
        detectados = {norm(p) for p in pii}
        acertos = 0
        for gp in g["pii"]:
            gn = norm(gp["valor"])
            if gn and len(gn) >= 3 and any(gn in t or t in gn for t in detectados):
                acertos += 1
        rec = acertos / len(g["pii"])
        por_regime.setdefault(g["regime"], []).append(rec)
        print(f"[{i+1}/{len(gt)}] {g['arquivo']} recall={rec:.2f}", flush=True)

    print("\n=== RESULTADO HF+LoRA ===")
    todos = []
    for reg, rs in por_regime.items():
        m = statistics.mean(rs)
        d = statistics.stdev(rs) if len(rs) > 1 else 0
        todos.extend(rs)
        print(f"{reg}: {m:.4f} ± {d:.4f} (n={len(rs)})")
    print(f"GERAL: {statistics.mean(todos):.4f} ± {statistics.stdev(todos):.4f} (n={len(todos)})")


if __name__ == "__main__":
    main()
