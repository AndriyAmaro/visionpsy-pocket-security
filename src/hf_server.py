"""
Mini-servidor local que emula /v1/chat/completions usando o modelo HF + adapter LoRA.
Roda na GPU local (RTX 4050 6GB aguenta 850M bf16 + LoRA).
Uso: uv run --with torch --with transformers --with peft --with flask --with pillow python3 src/hf_server.py [--adapter adapter_out] [--port 8081]
"""
import argparse
import base64
import io
import json
import time

import torch
from flask import Flask, request, jsonify
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor
from peft import PeftModel

app = Flask(__name__)
MODEL = None
PROC = None

@app.route("/v1/chat/completions", methods=["POST"])
def chat():
    global MODEL, PROC
    data = request.json
    msgs = data["messages"]
    max_tokens = data.get("max_tokens", 600)
    temp = data.get("temperature", 0.0)
    img = None
    prompt = ""
    for m in msgs:
        for c in m["content"]:
            if c["type"] == "image_url":
                url = c["image_url"]["url"]
                b64 = url.split(",", 1)[1]
                img = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
            elif c["type"] == "text":
                prompt += c["text"]
    conv = [{"role": "user", "content": ([{"type": "image"}] if img else []) + [{"type": "text", "text": prompt}]}]
    text = PROC.apply_chat_template(conv, tokenize=False, add_generation_prompt=True)
    t0 = time.time()
    if img is not None:
        enc = PROC(images=[img], text=[text], return_tensors="pt").to(MODEL.device)
    else:
        enc = PROC(text=[text], return_tensors="pt").to(MODEL.device)
    with torch.no_grad():
        out = MODEL.generate(**enc, max_new_tokens=max_tokens, do_sample=(temp > 0), temperature=temp if temp > 0 else None, pad_token_id=PROC.tokenizer.eos_token_id)
    resp = PROC.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return jsonify({
        "choices": [{"message": {"content": resp}}],
        "usage": {"prompt_tokens": int(enc["input_ids"].shape[1]), "completion_tokens": int(out.shape[1] - enc["input_ids"].shape[1])},
    })

@app.route("/v1/models", methods=["GET"])
def models():
    return jsonify({"data": [{"id": "VisionPsy2-850M+LoRA"}]})

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--port", type=int, default=8081)
    args = ap.parse_args()
    print("Carregando modelo HF...", flush=True)
    MODEL = AutoModelForImageTextToText.from_pretrained("qvac/VisionPsy2-850M", dtype=torch.bfloat16, device_map="auto")
    if args.adapter:
        MODEL = PeftModel.from_pretrained(MODEL, args.adapter)
        print(f"Adapter {args.adapter} aplicado", flush=True)
    PROC = AutoProcessor.from_pretrained("qvac/VisionPsy2-850M")
    print(f"Servidor HF na porta {args.port}", flush=True)
    app.run(port=args.port, host="127.0.0.1")
