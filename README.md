# CLINICAL ASSIST AI — On-Premise Healthcare Small Language Model (SLM)

An on-premise, offline-capable Clinical Documentation Assistant powered by a Small Language Model (`Qwen/Qwen2.5-1.5B-Instruct`) with modular LoRA/QLoRA adapters.

> **Clinical Scope Disclaimer**: This software is a **clinical documentation assistant only**. It is **not** a diagnostic system, treatment recommender, or medical advice chatbot. All generated outputs remain in a `requires_clinician_review` state and require human clinician verification before use.

---

## 1. Project Overview
Clinical Assist AI performs two independent clinical documentation tasks locally without sending any clinical text to external AI APIs:
1. **Task 1 — Contextual Clinical Abbreviation Resolution**: Disambiguates biomedical and Indian clinical shorthand (`PT`, `OD`, `BD`, `TDS`, `QID`, `HS`, `SOS`, `PRN`, `SOB`, `H/O`, `C/O`, `R/V`, `DM2`, `BP`, `HR`, etc.) using surrounding context and abstains when context is insufficient.
2. **Task 2 — Clinical Instruction Simplification & Translation**: Rewrites discharge instructions into ~13-year-old reading level English and translates them into **Bengali** or **Hindi** while preserving every medication name, dosage, unit, frequency, duration, follow-up date, and emergency warning.

## 2. System Architecture
```
Base Model (Qwen2.5-1.5B-Instruct, <= 8 GB VRAM)
  ├── Task 1 LoRA Adapter: Contextual Abbreviation Resolution
  └── Task 2 LoRA Adapter: Clinical Instruction Simplification (EN -> BN / HI)
        │
        ├── FastAPI Backend (Auth, SQLite Audit Log, Safety Engine)
        └── React + TypeScript + Tailwind Dashboard (CLINICAL ASSIST AI)
```

## 3. Technology Stack
- **AI/ML**: Python 3.11+, PyTorch, Hugging Face Transformers, Datasets, PEFT (LoRA/QLoRA), TRL, BitsAndBytes (CUDA), Accelerate, SentencePiece, Scikit-learn, Pandas, NumPy, Evaluate, Textstat.
- **Backend**: FastAPI, Pydantic, Uvicorn, SQLite.
- **Frontend**: React, TypeScript, Vite, Tailwind CSS, Lucide Icons, Recharts.
- **Testing**: Pytest.

## 4. Prerequisites
- Python 3.11+ (`uv` or `venv`)
- Node.js 20+ and `npm`
- Optional for local GPU inference: NVIDIA GPU with ≤ 8 GB VRAM (CUDA) or Apple Silicon (MPS); CPU fallback is supported.
- Google Colab or Kaggle account (free T4/P100 GPU) for LoRA/QLoRA training.

## 5. Installation
```bash
# 1. Python environment
uv venv .venv --python python3.11
source .venv/bin/activate
uv pip install -r requirements.txt

# 2. Frontend dependencies
cd frontend
npm install
cd ..
```

## 6. Environment Configuration
```bash
cp .env.example .env
```
Key variables in `.env`:
- `APP_MODE=demo` (`demo` for rule-based starter mode, `local_llm` for local Hugging Face weights)
- `OFFLINE_MODE=true` (sets `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`)
- `API_AUTH_TOKEN=clinical-assist-local-dev-token`

## 7. Dataset Downloading
Use only public, legally usable datasets (zero real patient data):
- **Indian Clinical 100-Item Test Set** (included): `python3 ml/data/build_indian_test_dataset.py`
- **MeDAL / MedMCQA / MTSamples**: Download via `ml/notebooks/03_medal_data_preparation.ipynb` or `ml/data/dataset_manager.py` when online.

## 8. Dataset Preparation
`ml/preprocessing/cleaner.py` performs Unicode normalization, exact & near-duplicate removal, deterministic train/val/test splitting (`seed=42`), contamination checks, and flags incomplete records (`needs_review=True`) instead of silently dropping them.

## 9. Base Model Setup
Models are **never** downloaded automatically. When ready (~3.1 GB disk space required):
```bash
python3 scripts/download_base_model.py
```

## 10. Training Task 1 (Colab / Kaggle or Local GPU)
Run `ml/notebooks/05_task1_lora_training.ipynb` or:
```bash
python3 -m ml.training.train_task1_lora --base-model Qwen/Qwen2.5-1.5B-Instruct
```

## 11. Training Task 2 (Colab / Kaggle or Local GPU)
Run `ml/notebooks/06_task2_lora_training.ipynb` or:
```bash
python3 -m ml.training.train_task2_lora --base-model Qwen/Qwen2.5-1.5B-Instruct --language Bengali
```

## 12. Evaluation
Run Baseline C automated evaluation and export JSON/CSV to `reports/evaluation/`:
```bash
python3 -c "from ml.evaluation.evaluator import run_baseline_c_evaluations; print(run_baseline_c_evaluations())"
```
Use `ml/notebooks/07_model_evaluation.ipynb` to evaluate Baseline A (untrained 1.5B), Baseline B (7B-14B), and fine-tuned adapters.

## 13. Quantization & Performance Benchmarking
```bash
python3 -m ml.quantization.benchmark --quantizations none 4bit 8bit --device auto
```
Results are saved to `reports/performance/benchmark_results.json`.

## 14. Running the Backend
```bash
source .venv/bin/activate
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

## 15. Running the Frontend
```bash
cd frontend
npm run dev
```
Open `http://127.0.0.1:5173`. Or start both with `./scripts/start_local.sh` and stop with `./scripts/stop_local.sh`.

## 16. Running Offline
1. Download base model weights (`scripts/download_base_model.py`) and copy trained adapters into `models/task1/` and `models/task2/`.
2. Set `OFFLINE_MODE=true` in `.env`.
3. Disconnect from the internet and start the app; `tests/test_safety_and_offline.py` verifies zero outbound socket connections.

## 17. Running Automated Tests
```bash
.venv/bin/pytest -v
```

## 18. Exporting & Importing Trained Adapters
1. In Colab/Kaggle, run `ml/notebooks/09_model_export.ipynb` to produce `task1_adapter_export.zip` and `task2_adapter_export.zip`.
2. Unzip into `models/task1/abbreviation_lora/` and `models/task2/simplification_lora/`.
3. Open **Model Management** in the UI, select the adapter, and click **Load Local Model**.

## 19. Known Limitations
- **Not clinically validated or production-ready**: All outputs require clinician review.
- **macOS / CPU Quantization**: BitsAndBytes 4-bit/8-bit quantization requires NVIDIA CUDA; macOS/CPU runs in FP16/FP32 fallback.
- **Readability Metric**: Flesch-Kincaid Grade Level is not calibrated for Indian English drug nomenclature or Bengali/Hindi scripts.
- **Demo Mode**: Without downloaded/trained weights, the system uses deterministic rule-based baselines (`demo_rule_based`).

## 20. Troubleshooting
- **401 Unauthorized**: Ensure `X-API-Key` matches `API_AUTH_TOKEN` in `.env` (default `clinical-assist-local-dev-token`).
- **Offline Model Not Found**: Run `python3 scripts/download_base_model.py` while online before enabling `OFFLINE_MODE=true`.
- **4-bit/8-bit Error on Mac**: Select `Quantization: None` on Apple Silicon or CPU.
