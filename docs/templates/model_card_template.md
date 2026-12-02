# Model Card Template — Clinical Assist AI

- **Model Name**: `[e.g., Clinical-Assist-Qwen2.5-1.5B-LoRA]`
- **Base Model**: `Qwen/Qwen2.5-1.5B-Instruct` (Apache-2.0)
- **Adapters**:
  - Task 1 LoRA: Contextual Clinical Abbreviation Resolution
  - Task 2 LoRA: Clinical Instruction Simplification & Bengali/Hindi Translation
- **Intended Use**: On-premise clinical documentation assistance only, with mandatory clinician review.
- **Out-of-Scope / Prohibited Uses**: Autonomous diagnosis, treatment recommendations, prescriptions, drug interaction checks, dose calculations.
- **Hardware Target**: <= 8 GB GPU VRAM (4-bit/8-bit QLoRA) with CPU fallback.
- **Evaluation Results**: `[Insert observed metrics from reports/evaluation/latest_evaluation.json — do not fabricate]`
- **Safety & Limitations**: `[Insert observed adversarial suite pass rate and known failure modes]`
