"""
Merge do LoRA (adapter_out/) no modelo base qvac/VisionPsy2-850M e export GGUF Q4_K_M.
Roda na Vast.ai (RTX 4090): python merge_lora_gguf.py
Saída: /root/modelo_merge (HF bf16 mergeado) → llama.cpp convert → VisionPsy2-850M-q4_k_m-imat-LORA.gguf
"""
import os, sys, torch
from transformers import AutoModelForImageTextToText, AutoProcessor
from peft import PeftModel

BASE = "qvac/VisionPsy2-850M"
ADAPTER = "/root/adapter_out"
OUT_HF = "/root/modelo_merge"
OUT_GGUF = "/root/VisionPsy2-850M-q4_k_m-imat-LORA.gguf"

def main():
    print("carregando base...", flush=True)
    model = AutoModelForImageTextToText.from_pretrained(BASE, dtype=torch.bfloat16, device_map="auto")
    print("carregando adapter...", flush=True)
    model = PeftModel.from_pretrained(model, ADAPTER)
    print("merge...", flush=True)
    model = model.merge_and_unload()
    model.save_pretrained(OUT_HF, safe_serialization=True)
    proc = AutoProcessor.from_pretrained(BASE)
    proc.save_pretrained(OUT_HF)
    print("HF mergeado salvo em", OUT_HF, flush=True)

    # converte pra GGUF Q4_K_M via llama.cpp
    import subprocess
    conv = "/root/llama.cpp/convert_hf_to_gguf.py"
    r = subprocess.run([sys.executable, conv, OUT_HF, "--outfile", OUT_GGUF, "--outtype", "q4_k_m"],
                       capture_output=True, text=True)
    print(r.stdout[-2000:])
    print(r.stderr[-2000:])
    if os.path.exists(OUT_GGUF):
        print("GGUF LoRA gerado:", OUT_GGUF, os.path.getsize(OUT_GGUF) / 1e6, "MB")
    # mmproj também precisa: copia do base GGUF original
    import shutil
    mm = "/root/mmproj-VisionPsy2-850M-q8.gguf"
    if not os.path.exists(mm):
        subprocess.run(["curl", "-L", "-o", mm,
                        "https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/main/mmproj-VisionPsy2-850M-q8.gguf"])
    print("mmproj:", mm, os.path.getsize(mm) / 1e6, "MB")

if __name__ == "__main__":
    main()
