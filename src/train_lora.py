"""
Treino QLoRA leve no VisionPsy2-850M (HF original qvac/VisionPsy2-850M).
Roda na Vast (RTX 4090 24GB). Dataset: treino_borrado/train.jsonl (300 pares, mesma dégradation do teste).

QLoRA 4-bit, LoRA r=16 alpha=32, lr 2e-4, 3 épocas, batch 4 grad_accum 4.
Saída: adapter LoRA em ./adapter_out (pequeno, ~50-100MB) — baixa pra aplicar local.
"""
import json
import os
import sys

import torch
from datasets import load_dataset
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig, TrainingArguments
from trl import SFTConfig, SFTTrainer

MODEL_ID = "qvac/VisionPsy2-850M"
DATA = os.path.join(os.path.dirname(__file__), "..", "dataset", "treino_borrado", "train.jsonl")
OUT = os.path.join(os.path.dirname(__file__), "..", "adapter_out")


def main():
    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL_ID, quantization_config=bnb, device_map="auto", dtype=torch.bfloat16,
    )
    model = prepare_model_for_kbit_training(model)
    processor = AutoProcessor.from_pretrained(MODEL_ID)

    lora = LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.05,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()

    ds = load_dataset("json", data_files=DATA, split="train")
    # holdout: últimos 30 pares pra validação simples
    split = ds.train_test_split(test_size=30, seed=42)
    train_ds, val_ds = split["train"], split["test"]

    args = SFTConfig(
        output_dir=OUT,
        num_train_epochs=3,
        per_device_train_batch_size=4,
        gradient_accumulation_steps=4,
        learning_rate=2e-4,
        lr_scheduler_type="cosine",
        warmup_ratio=0.1,
        logging_steps=10,
        save_strategy="epoch",
        bf16=True,
        max_length=2048,
        dataset_text_field=None,  # usamos messages
        report_to="none",
        remove_unused_columns=False,
    )

    trainer = SFTTrainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        processing_class=processor,
    )
    trainer.train()
    trainer.save_model(OUT)
    processor.save_pretrained(OUT)
    print(f"Adapter salvo em {OUT}")


if __name__ == "__main__":
    main()
