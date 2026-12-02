"""Generate the 9 sequential Google Colab & Kaggle notebooks in ml/notebooks/."""

from __future__ import annotations

import json
from pathlib import Path

NOTEBOOKS_DIR = Path(__file__).resolve().parents[1] / "ml" / "notebooks"


def make_nb(cells: list[tuple[str, str]]) -> dict:
    nb_cells = []
    for kind, src in cells:
        lines = [line + "\n" for line in src.strip("\n").splitlines()]
        if lines:
            lines[-1] = lines[-1].rstrip("\n")
        cell = {
            "cell_type": kind,
            "metadata": {},
            "source": lines,
        }
        if kind == "code":
            cell["execution_count"] = None
            cell["outputs"] = []
        nb_cells.append(cell)
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "cells": nb_cells,
    }


NOTEBOOKS: dict[str, list[tuple[str, str]]] = {
    "01_environment_setup.ipynb": [
        ("markdown", "# 01 — Environment Setup (Google Colab & Kaggle)\n\nInstalls compatible dependencies, mounts Google Drive (on Colab) or configures `/kaggle/working`, and verifies GPU VRAM (target <= 8 GB inference)."),
        ("code", "import os, torch\nIS_COLAB = 'COLAB_GPU' in os.environ\nIS_KAGGLE = os.path.exists('/kaggle/working')\nWORK_DIR = '/content/drive/MyDrive/clinical_assist_ai' if IS_COLAB else ('/kaggle/working/clinical_assist_ai' if IS_KAGGLE else os.getcwd())\nos.makedirs(WORK_DIR, exist_ok=True)\nprint('WORK_DIR:', WORK_DIR)\nprint('CUDA available:', torch.cuda.is_available())\nif torch.cuda.is_available():\n    print('GPU:', torch.cuda.get_device_name(0))"),
        ("code", "!pip install -q torch transformers datasets peft trl bitsandbytes accelerate sentencepiece scikit-learn pandas textstat matplotlib pyyaml"),
    ],
    "02_base_model_testing.ipynb": [
        ("markdown", "# 02 — Base Model Testing (`Qwen/Qwen2.5-1.5B-Instruct`)\n\nLoads the untrained base model in 4-bit / FP16 and verifies basic Task 1 & Task 2 prompt responses and GPU memory."),
        ("code", "import torch\nfrom transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig\nMODEL_ID = 'Qwen/Qwen2.5-1.5B-Instruct'\nbnb_cfg = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.bfloat16)\ntokenizer = AutoTokenizer.from_pretrained(MODEL_ID)\nmodel = AutoModelForCausalLM.from_pretrained(MODEL_ID, quantization_config=bnb_cfg, device_map='auto')\nprint('Peak VRAM (GB):', round(torch.cuda.max_memory_allocated() / 1024**3, 3))"),
        ("code", "prompt = 'Disambiguate PT in: The patient was referred to PT for rehabilitation.'\ninputs = tokenizer(prompt, return_tensors='pt').to(model.device)\nout = model.generate(**inputs, max_new_tokens=64)\nprint(tokenizer.decode(out[0], skip_special_tokens=True))"),
    ],
    "03_medal_data_preparation.ipynb": [
        ("markdown", "# 03 — MeDAL Dataset Preparation\n\nDownloads public MeDAL dataset, runs cleaning, exact/near deduplication, train/val/test splitting, and contamination checks."),
        ("code", "from datasets import load_dataset\nimport json, os\n# Load a manageable subset for Colab/Kaggle T4 training\nds = load_dataset('medal', split='train[:10000]')\nprint('Loaded MeDAL records:', len(ds))\nos.makedirs('datasets/train/task1', exist_ok=True)\nds.to_json('datasets/train/task1/medal_raw_10k.jsonl', orient='records', lines=True)"),
        ("code", "from ml.preprocessing.cleaner import clean_and_deduplicate, split_dataset, check_contamination\nrecords = [dict(r) for r in ds]\ncleaned, report = clean_and_deduplicate(records, text_key='TEXT')\ntrain_s, val_s, test_s = split_dataset(cleaned, seed=42)\nprint('Cleaning report:', report)\nprint('Contamination check:', check_contamination(train_s, test_s, text_key='TEXT'))"),
    ],
    "04_indian_test_dataset.ipynb": [
        ("markdown", "# 04 — Indian Clinical Shorthand Test Dataset (100 Items)\n\nBuilds and inspects the 100-item Indian clinical shorthand benchmark (`OD`, `BD`, `TDS`, `QID`, `HS`, `SOS`, `PRN`, `SOB`, `H/O`, `C/O`, `R/V`, `DM2`, `BP`, `HR`, `PT`)."),
        ("code", "from ml.data.build_indian_test_dataset import build_dataset\nimport json\npath = build_dataset()\nitems = json.loads(path.read_text())\nprint('Total items:', len(items))\nprint('Sample:', items[0])"),
    ],
    "05_task1_lora_training.ipynb": [
        ("markdown", "# 05 — Task 1 LoRA / QLoRA Fine-Tuning (Abbreviation Resolution)\n\nFine-tunes `Qwen2.5-1.5B-Instruct` with QLoRA on Task 1 data, saves adapter, training logs, and loss curves."),
        ("code", "from pathlib import Path\nfrom ml.training.train_task1_lora import train_task1\nres = train_task1(\n    base_model='Qwen/Qwen2.5-1.5B-Instruct',\n    train_file=Path('datasets/train/task1/train.jsonl'),\n    val_file=Path('datasets/validation/task1/val.jsonl'),\n    output_dir=Path('models/task1/abbreviation_lora'),\n    config_path=Path('configs/training_config.yaml'),\n    use_qlora=True,\n)\nprint(res)"),
    ],
    "06_task2_lora_training.ipynb": [
        ("markdown", "# 06 — Task 2 LoRA / QLoRA Fine-Tuning (Instruction Simplification & Bengali/Hindi)\n\nFine-tunes a separate LoRA adapter for clinical instruction simplification and bilingual translation."),
        ("code", "from pathlib import Path\nfrom ml.training.train_task2_lora import train_task2\nres = train_task2(\n    base_model='Qwen/Qwen2.5-1.5B-Instruct',\n    train_file=Path('datasets/processed/synthetic_task2_samples.jsonl'),\n    val_file=Path('datasets/validation/task2/val.jsonl'),\n    output_dir=Path('models/task2/simplification_lora'),\n    config_path=Path('configs/training_config.yaml'),\n    target_language='Bengali',\n    use_qlora=True,\n)\nprint(res)"),
    ],
    "07_model_evaluation.ipynb": [
        ("markdown", "# 07 — Model & Baseline Evaluation\n\nEvaluates Baseline A (Untrained 1.5B), Baseline B (7B-14B if hardware permits), Baseline C (Rule-Based), and fine-tuned adapters on Indian 100 + MeDAL + Task 2."),
        ("code", "from ml.evaluation.evaluator import run_baseline_c_evaluations\nreport = run_baseline_c_evaluations()\nprint('Baseline C Indian 100 accuracy:', report['baselines']['Baseline C (Rule-Based System)']['task1_indian_100']['exact_match_accuracy'])"),
    ],
    "08_quantization_benchmark.ipynb": [
        ("markdown", "# 08 — Quantization & Performance Benchmark\n\nMeasures 4-bit, 8-bit, and FP16 GPU peak memory (<= 8 GB target), tokens/sec, and latency."),
        ("code", "from ml.quantization.benchmark import run_benchmark\nreport = run_benchmark(['none', '4bit', '8bit'], device='auto')\nprint(report)"),
    ],
    "09_model_export.ipynb": [
        ("markdown", "# 09 — Model Adapter Export for Local Offline Use\n\nZips `models/task1/abbreviation_lora` and `models/task2/simplification_lora` for download to your local `models/` directory."),
        ("code", "import shutil\nfor task, folder in [('task1', 'models/task1/abbreviation_lora'), ('task2', 'models/task2/simplification_lora')]:\n    import os\n    if os.path.exists(folder):\n        shutil.make_archive(f'{task}_adapter_export', 'zip', folder)\n        print(f'Exported {task}_adapter_export.zip')\n    else:\n        print(f'Skipping {folder} (not trained yet)')"),
    ],
}


def main() -> None:
    NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    for filename, cells in NOTEBOOKS.items():
        path = NOTEBOOKS_DIR / filename
        with path.open("w", encoding="utf-8") as fh:
            json.dump(make_nb(cells), fh, indent=2)
    print(f"Generated {len(NOTEBOOKS)} notebooks in {NOTEBOOKS_DIR}")


if __name__ == "__main__":
    main()
