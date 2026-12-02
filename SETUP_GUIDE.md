# CLINICAL ASSIST AI — Setup Guide (Windows, macOS & Linux)

This guide walks you through setting up and running **CLINICAL ASSIST AI** locally, verifying the automated test suite, training LoRA adapters on Google Colab/Kaggle, and running offline inference.

---

## 1. Windows Setup (PowerShell)

### 1.1 Prerequisites
Install the following on your Windows laptop:
- **Git**: https://git-scm.com/download/win
- **Python 3.11+**: https://www.python.org/downloads/ *(check **"Add Python to PATH"** during installation)*
- **Node.js 20+ (includes `npm`)**: https://nodejs.org/
- *(Optional, only if using an NVIDIA GPU)*: Latest NVIDIA drivers + CUDA Toolkit.

### 1.2 Clone the Repository
```powershell
git clone https://github.com/ABVicky/CLINICAL-ASSIST-AI.git
cd CLINICAL-ASSIST-AI
```

### 1.3 Create Python Virtual Environment & Install Dependencies
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> If PowerShell blocks script execution on `Activate.ps1`, run once:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

*(Optional — only if you have an NVIDIA CUDA GPU on Windows and want 4-bit/8-bit quantization locally):*
```powershell
pip install bitsandbytes
```

### 1.4 Configure Environment Variables
```powershell
Copy-Item .env.example .env
```

Default `.env` settings:
- `APP_MODE=demo` — runs immediately using the deterministic rule-based baseline without requiring a 3.1 GB model download.
- `OFFLINE_MODE=true` — blocks outbound Hugging Face Hub calls during inference.
- `API_AUTH_TOKEN=clinical-assist-local-dev-token` — local API key used by the frontend.

### 1.5 Install Frontend Dependencies
```powershell
cd frontend
npm install
cd ..
```

### 1.6 Run Automated Tests
With `.venv` activated from the project root:
```powershell
pytest -v
```
Expected result: **11 passed** (API auth & schemas, Task 1 & Task 2 workflows, 25/25 adversarial safety cases, offline socket isolation, dataset preprocessing, and evaluation export).

### 1.7 Start the Application on Windows
Open **two PowerShell terminals** in `CLINICAL-ASSIST-AI`:

**Terminal 1 — Backend (FastAPI):**
```powershell
.\.venv\Scripts\Activate.ps1
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — Frontend (React + Vite):**
```powershell
cd frontend
npm run dev
```

Open **http://127.0.0.1:5173** in your browser.

---

## 2. macOS / Linux Setup

```bash
git clone https://github.com/ABVicky/CLINICAL-ASSIST-AI.git
cd CLINICAL-ASSIST-AI
cp .env.example .env

# Python 3.11+
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Frontend
cd frontend && npm install && cd ..

# Run tests
pytest -v

# Start both backend and frontend
./scripts/start_local.sh
# Stop both
./scripts/stop_local.sh
```

---

## 3. Downloading the Base Model & Importing Trained Adapters

### 3.1 Download Base Weights (`Qwen/Qwen2.5-1.5B-Instruct`, ~3.1 GB)
While connected to the internet:
```powershell
.\.venv\Scripts\Activate.ps1
python scripts\download_base_model.py
```

### 3.2 Train & Export Adapters on Google Colab / Kaggle
If your laptop does not have an NVIDIA GPU:
1. Run `ml/notebooks/01_environment_setup.ipynb` through `06_task2_lora_training.ipynb` sequentially on a Colab/Kaggle T4 GPU.
2. Run `ml/notebooks/09_model_export.ipynb` to download `task1_adapter_export.zip` and `task2_adapter_export.zip`.
3. Extract them locally:
   - Task 1 adapter -> `models/task1/abbreviation_lora/`
   - Task 2 adapter -> `models/task2/simplification_lora/`

### 3.3 Load Model in the Dashboard (Offline)
1. Ensure `OFFLINE_MODE=true` in `.env`.
2. Open **Model Management** in the web UI (`http://127.0.0.1:5173`).
3. Select your adapter (`Task 1 LoRA` or `Task 2 LoRA`) and quantization (`None` on CPU/Apple Silicon, or `4-bit`/`8-bit` on NVIDIA CUDA GPU).
4. Click **Load Local Model**.

---

## 4. Troubleshooting

| Issue | Fix |
|---|---|
| `Activate.ps1` blocked in PowerShell | Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` |
| `401 Unauthorized` from API | Verify `X-API-Key` matches `API_AUTH_TOKEN` in `.env` (`clinical-assist-local-dev-token`) |
| `Offline mode is enabled and base model was not found` | Run `python scripts/download_base_model.py` while online first |
| `4bit/8bit BitsAndBytes quantization requires an NVIDIA CUDA GPU` | Select `None (FP16/FP32)` quantization when running on CPU or macOS |
| Port `8000` or `5173` already in use | Stop existing processes or pass `--port` to `uvicorn` / `vite` |
