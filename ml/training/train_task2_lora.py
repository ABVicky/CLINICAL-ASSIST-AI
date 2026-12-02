"""Task 2: Clinical Instruction Simplification & Bilingual Translation — LoRA/QLoRA Fine-Tuning.

Trains a dedicated LoRA adapter for simplifying clinical discharge instructions into
~13-year-old reading level English + Bengali or Hindi without adding or omitting facts.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml

from ml.training.train_task1_lora import save_loss_curve

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def format_task2_prompt(example: dict[str, Any], target_language: str = "Bengali") -> str:
    """Format a Task 2 bilingual instruction example for supervised fine-tuning."""
    instructions = example["instructions"]
    simple_en = example["simple_english"]
    lang_key = target_language.lower()
    translated = example.get(lang_key, example.get("translated_text", ""))

    target_json = json.dumps(
        {
            "simple_english": simple_en,
            "translated_text": translated,
            "target_language": target_language,
        },
        ensure_ascii=False,
    )
    return (
        "### Instruction:\n"
        f"Rewrite the clinical instructions into simple English (~13-year-old reading level) and {target_language}. "
        "Preserve all medication names, dosages, units, frequencies, durations, follow-up dates, and emergency warnings. "
        "Do not add any new medical facts. Return valid JSON.\n\n"
        f"Clinical Instructions: {instructions}\n"
        f"Target Language: {target_language}\n\n"
        "### Response:\n"
        f"{target_json}"
    )


def train_task2(
    base_model: str,
    train_file: Path,
    val_file: Path,
    output_dir: Path,
    config_path: Path,
    target_language: str = "Bengali",
    use_qlora: bool = True,
) -> dict[str, Any]:
    """Run Task 2 LoRA/QLoRA fine-tuning."""
    import torch
    from datasets import load_dataset
    from peft import LoraConfig, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, TrainingArguments
    from trl import SFTTrainer

    with config_path.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)

    t_cfg = cfg["task2_training"]
    l_cfg = cfg["lora"]
    q_cfg = cfg["qlora"]
    seed = cfg.get("seed", 42)

    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "training_config_snapshot.yaml").open("w", encoding="utf-8") as fh:
        yaml.safe_dump(cfg, fh)

    tokenizer = AutoTokenizer.from_pretrained(base_model, trust_remote_code=False)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model_kwargs: dict[str, Any] = {"trust_remote_code": False}
    if use_qlora and torch.cuda.is_available():
        compute_dtype = torch.bfloat16 if q_cfg.get("bnb_4bit_compute_dtype") == "bfloat16" else torch.float16
        model_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type=q_cfg.get("bnb_4bit_quant_type", "nf4"),
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=q_cfg.get("bnb_4bit_use_double_quant", True),
        )
        model_kwargs["device_map"] = "auto"

    model = AutoModelForCausalLM.from_pretrained(base_model, **model_kwargs)
    if use_qlora and torch.cuda.is_available():
        model = prepare_model_for_kbit_training(model)

    lora_config = LoraConfig(
        r=l_cfg["r"],
        lora_alpha=l_cfg["lora_alpha"],
        lora_dropout=l_cfg["lora_dropout"],
        bias=l_cfg["bias"],
        task_type=l_cfg["task_type"],
        target_modules=l_cfg["target_modules"],
    )

    train_ds = load_dataset("json", data_files=str(train_file), split="train")
    val_ds = load_dataset("json", data_files=str(val_file), split="train") if val_file.exists() else None

    train_ds = train_ds.map(lambda ex: {"text": format_task2_prompt(ex, target_language)})
    if val_ds is not None:
        val_ds = val_ds.map(lambda ex: {"text": format_task2_prompt(ex, target_language)})

    training_args = TrainingArguments(
        output_dir=str(output_dir),
        num_train_epochs=t_cfg["num_train_epochs"],
        per_device_train_batch_size=t_cfg["per_device_train_batch_size"],
        gradient_accumulation_steps=t_cfg["gradient_accumulation_steps"],
        learning_rate=float(t_cfg["learning_rate"]),
        logging_steps=t_cfg["logging_steps"],
        eval_strategy="steps" if val_ds is not None else "no",
        eval_steps=t_cfg["eval_steps"],
        save_steps=t_cfg["save_steps"],
        save_total_limit=2,
        seed=seed,
        bf16=torch.cuda.is_available() and torch.cuda.is_bf16_supported(),
        fp16=torch.cuda.is_available() and not torch.cuda.is_bf16_supported(),
        report_to="none",
    )

    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        peft_config=lora_config,
        dataset_text_field="text",
        max_seq_length=t_cfg["max_seq_length"],
        tokenizer=tokenizer,
    )

    result = trainer.train()
    trainer.model.save_pretrained(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))

    log_path = output_dir / "training_logs.json"
    with log_path.open("w", encoding="utf-8") as fh:
        json.dump(trainer.state.log_history, fh, indent=2)

    save_loss_curve(trainer.state.log_history, output_dir / "loss_curve.png")
    return {"output_dir": str(output_dir), "target_language": target_language, "metrics": result.metrics}


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Task 2 LoRA adapter.")
    parser.add_argument("--base-model", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--train-file", type=Path, default=PROJECT_ROOT / "datasets/processed/synthetic_task2_samples.jsonl")
    parser.add_argument("--val-file", type=Path, default=PROJECT_ROOT / "datasets/validation/task2/val.jsonl")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "models/task2/simplification_lora")
    parser.add_argument("--config", type=Path, default=PROJECT_ROOT / "configs/training_config.yaml")
    parser.add_argument("--language", default="Bengali", choices=["Bengali", "Hindi"])
    parser.add_argument("--no-qlora", action="store_true")
    args = parser.parse_args()

    res = train_task2(
        base_model=args.base_model,
        train_file=args.train_file,
        val_file=args.val_file,
        output_dir=args.output_dir,
        config_path=args.config,
        target_language=args.language,
        use_qlora=not args.no_qlora,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
