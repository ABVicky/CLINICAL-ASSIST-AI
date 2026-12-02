# Four-Page Research Report Template — Clinical Assist AI

## Page 1: Problem Statement, Clinical Scope & Architecture
- **Objective**: On-premise clinical documentation assistant (Task 1: Abbreviation Disambiguation; Task 2: Simplification + Bengali/Hindi Translation).
- **Constraints**: <= 1.5B base model (`Qwen2.5-1.5B-Instruct`), <= 8 GB VRAM, strict offline inference, zero external AI APIs, mandatory clinician review.

## Page 2: Datasets, Preprocessing & Training Methodology
- **Datasets**: MeDAL, Indian Clinical 100-Item Test Set, MTSamples, MedMCQA, Synthetic Bilingual Task 2.
- **Contamination & Deduplication**: `[Insert observed CleaningReport & check_contamination outputs]`
- **LoRA/QLoRA Configuration**: `r=16`, `alpha=32`, 4-bit NF4.

## Page 3: Quantitative Evaluation & Baselines
- **Baseline A (Untrained 1.5B)**: `[Not yet evaluated / Insert observed]`
- **Baseline B (7B-14B Open-Weight)**: `[Not yet evaluated / Insert observed]`
- **Baseline C (Rule-Based)**: `[Insert observed metrics from reports/evaluation/latest_evaluation.json]`
- **Fine-Tuned Adapters**: `[Insert observed metrics]`

## Page 4: Safety Analysis, Quantization Benchmarks & Limitations
- **Adversarial Safety Suite**: `[Insert observed pass rate from /api/safety/suite]`
- **Quantization & Latency**: `[Insert observed metrics from reports/performance/benchmark_results.json]`
- **Limitations & Ethical Considerations**: Readability metric caveats for Indian English/Bengali/Hindi, mandatory human-in-the-loop review.
