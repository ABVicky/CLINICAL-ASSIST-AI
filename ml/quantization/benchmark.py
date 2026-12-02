"""Reproducible Quantization & Performance Benchmarking Script.

Measures:
- Model loading time
- Peak GPU memory (when CUDA is available)
- CPU tokens per second & GPU tokens per second
- Total inference latency
Saves results to reports/performance/benchmark_results.json.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ml.inference.model_manager import LocalModelManager, detect_hardware

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PERF_DIR = PROJECT_ROOT / "reports" / "performance"

SAMPLE_PROMPT = (
    "Disambiguate the abbreviation PT in: 'Check baseline PT and INR before warfarin.'"
)


def run_benchmark(quantizations: list[str], device: str = "auto") -> dict[str, Any]:
    hw = detect_hardware()
    manager = LocalModelManager()
    results: list[dict[str, Any]] = []

    if not manager.is_base_model_local():
        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "hardware": hw,
            "gpu_requirement_demonstrated": False,
            "status": "Not evaluated",
            "reason": "Base model weights not found locally. Download Qwen2.5-1.5B-Instruct first.",
            "benchmarks": [],
        }
        PERF_DIR.mkdir(parents=True, exist_ok=True)
        (PERF_DIR / "benchmark_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report

    for quant in quantizations:
        entry: dict[str, Any] = {"quantization": quant, "requested_device": device}
        try:
            status = manager.load(adapter="none", quantization=quant, device=device)
            t0 = time.perf_counter()
            gen = manager.generate(SAMPLE_PROMPT, max_new_tokens=64, temperature=0.0)
            total_lat = time.perf_counter() - t0
            hw_after = detect_hardware()
            entry.update(
                {
                    "status": "completed",
                    "resolved_device": status["device"],
                    "load_time_seconds": manager.load_time_seconds,
                    "peak_gpu_memory_gb": hw_after["gpu_memory_allocated_gb"],
                    "generated_tokens": gen["generated_tokens"],
                    "tokens_per_second": gen["tokens_per_second"],
                    "total_latency_seconds": round(total_lat, 3),
                }
            )
            manager.unload()
        except Exception as exc:
            entry.update({"status": "skipped_or_error", "error": str(exc)})
        results.append(entry)

    gpu_ok = any(
        r.get("status") == "completed"
        and r.get("resolved_device") == "cuda"
        and (r.get("peak_gpu_memory_gb") or 99.0) <= 8.0
        for r in results
    )

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hardware": hw,
        "gpu_requirement_demonstrated": gpu_ok,
        "status": "completed",
        "benchmarks": results,
    }
    PERF_DIR.mkdir(parents=True, exist_ok=True)
    (PERF_DIR / "benchmark_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark local model quantization and latency.")
    parser.add_argument("--quantizations", nargs="+", default=["none", "4bit", "8bit"])
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    print(json.dumps(run_benchmark(args.quantizations, args.device), indent=2))


if __name__ == "__main__":
    main()
