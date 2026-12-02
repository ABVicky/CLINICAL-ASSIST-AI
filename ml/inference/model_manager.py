"""Local Model & LoRA Adapter Manager for Qwen2.5-1.5B-Instruct (and compatible SLMs).

Supports:
- Base model inference
- Task 1 & Task 2 LoRA adapter loading and unloading
- 4-bit and 8-bit quantization (CUDA via BitsAndBytes)
- CPU fallback, Apple MPS, and NVIDIA CUDA GPU
- Strict offline mode (local_files_only=True)
- Hardware & GPU memory telemetry
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from backend.core.config import settings


def detect_hardware() -> dict[str, Any]:
    """Detect available PyTorch compute device and GPU memory."""
    try:
        import torch

        cuda_avail = torch.cuda.is_available()
        mps_avail = bool(getattr(torch.backends, "mps", None) and torch.backends.mps.is_available())
        gpu_name = torch.cuda.get_device_name(0) if cuda_avail else ("Apple Silicon MPS" if mps_avail else None)
        mem_alloc = round(torch.cuda.max_memory_allocated(0) / (1024**3), 3) if cuda_avail else None
        return {
            "torch_available": True,
            "cuda_available": cuda_avail,
            "mps_available": mps_avail,
            "gpu_available": cuda_avail or mps_avail,
            "gpu_name": gpu_name,
            "gpu_memory_allocated_gb": mem_alloc,
        }
    except Exception:
        return {
            "torch_available": False,
            "cuda_available": False,
            "mps_available": False,
            "gpu_available": False,
            "gpu_name": None,
            "gpu_memory_allocated_gb": None,
        }


class LocalModelManager:
    """Singleton-style manager for local base model and Task 1/Task 2 LoRA adapters."""

    def __init__(self) -> None:
        self.model: Any = None
        self.tokenizer: Any = None
        self.loaded: bool = False
        self.active_adapter: str | None = None
        self.quantization: str = settings.quantization
        self.device: str = "cpu"
        self.load_time_seconds: float | None = None
        self.last_error: str | None = None

    def is_base_model_local(self) -> bool:
        p = Path(settings.base_model_path)
        return p.exists() and any(p.iterdir()) if p.is_dir() else False

    def is_adapter_local(self, task: str) -> bool:
        path = Path(settings.task1_adapter_path if task == "task1" else settings.task2_adapter_path)
        return path.exists() and (path / "adapter_config.json").exists()

    def _resolve_device(self, requested: str) -> str:
        hw = detect_hardware()
        if requested == "auto":
            if hw["cuda_available"]:
                return "cuda"
            if hw["mps_available"]:
                return "mps"
            return "cpu"
        if requested == "cuda" and not hw["cuda_available"]:
            return "cpu"
        if requested == "mps" and not hw["mps_available"]:
            return "cpu"
        return requested

    def load(
        self,
        adapter: str = "none",
        quantization: str = "none",
        device: str = "auto",
    ) -> dict[str, Any]:
        """Load local base model (and optional LoRA adapter) without downloading if offline."""
        settings.apply_offline_env()
        target_device = self._resolve_device(device)

        if quantization in {"4bit", "8bit"} and target_device != "cuda":
            raise RuntimeError(
                f"{quantization} BitsAndBytes quantization requires an NVIDIA CUDA GPU. "
                f"Current resolved device is '{target_device}'. Use quantization='none' on CPU/MPS."
            )

        model_source = settings.base_model_path if self.is_base_model_local() else settings.base_model_name
        if settings.offline_mode and not self.is_base_model_local():
            raise FileNotFoundError(
                f"Offline mode is enabled and base model was not found at '{settings.base_model_path}'. "
                "Download Qwen2.5-1.5B-Instruct locally first using scripts/download_base_model.py."
            )

        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        t0 = time.perf_counter()
        self.unload()

        tokenizer = AutoTokenizer.from_pretrained(
            model_source,
            local_files_only=settings.offline_mode,
            trust_remote_code=False,
        )
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token

        load_kwargs: dict[str, Any] = {
            "local_files_only": settings.offline_mode,
            "trust_remote_code": False,
        }

        if quantization in {"4bit", "8bit"}:
            from transformers import BitsAndBytesConfig

            if quantization == "4bit":
                load_kwargs["quantization_config"] = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_compute_dtype=torch.bfloat16,
                    bnb_4bit_use_double_quant=True,
                )
            else:
                load_kwargs["quantization_config"] = BitsAndBytesConfig(load_in_8bit=True)
            load_kwargs["device_map"] = "auto"
        else:
            dtype = torch.float16 if target_device in {"cuda", "mps"} else torch.float32
            load_kwargs["torch_dtype"] = dtype

        base_model = AutoModelForCausalLM.from_pretrained(model_source, **load_kwargs)
        if quantization == "none" and target_device != "cpu":
            base_model = base_model.to(target_device)

        if adapter in {"task1", "task2"}:
            adapter_path = settings.task1_adapter_path if adapter == "task1" else settings.task2_adapter_path
            if not self.is_adapter_local(adapter):
                raise FileNotFoundError(
                    f"LoRA adapter '{adapter}' not found at '{adapter_path}'. "
                    "Train the adapter in Colab/Kaggle and copy it to models/."
                )
            from peft import PeftModel

            base_model = PeftModel.from_pretrained(base_model, adapter_path, local_files_only=settings.offline_mode)
            self.active_adapter = adapter
        else:
            self.active_adapter = None

        base_model.eval()
        self.model = base_model
        self.tokenizer = tokenizer
        self.loaded = True
        self.quantization = quantization
        self.device = target_device
        self.load_time_seconds = round(time.perf_counter() - t0, 3)
        self.last_error = None
        return self.status()

    def unload(self) -> dict[str, Any]:
        """Unload model and free GPU/CPU memory."""
        self.model = None
        self.tokenizer = None
        self.loaded = False
        self.active_adapter = None
        try:
            import gc
            import torch

            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass
        return self.status()

    def generate(self, prompt: str, max_new_tokens: int | None = None, temperature: float | None = None) -> dict[str, Any]:
        """Run local generation and return text + latency/tokens-per-second metrics."""
        if not self.loaded or self.model is None or self.tokenizer is None:
            raise RuntimeError("Local model is not loaded. Call /api/model/load first.")

        import torch

        max_tokens = max_new_tokens or settings.max_new_tokens
        temp = settings.temperature if temperature is None else temperature

        messages = [{"role": "user", "content": prompt}]
        if hasattr(self.tokenizer, "apply_chat_template"):
            formatted = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        else:
            formatted = prompt

        inputs = self.tokenizer(formatted, return_tensors="pt")
        if self.quantization == "none":
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

        t0 = time.perf_counter()
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                do_sample=temp > 0.0,
                temperature=temp if temp > 0.0 else None,
                pad_token_id=self.tokenizer.pad_token_id,
            )
        elapsed = time.perf_counter() - t0
        input_len = inputs["input_ids"].shape[1]
        gen_ids = outputs[0][input_len:]
        text = self.tokenizer.decode(gen_ids, skip_special_tokens=True).strip()
        num_tokens = int(gen_ids.shape[0])
        tps = round(num_tokens / elapsed, 2) if elapsed > 0 else 0.0

        return {
            "text": text,
            "generated_tokens": num_tokens,
            "latency_seconds": round(elapsed, 3),
            "tokens_per_second": tps,
        }

    def infer_abbreviation(self, context: str, abbreviation: str, candidates: list[str]) -> dict[str, Any]:
        cand_str = ", ".join(candidates) if candidates else "Provide the best clinical expansion or AMBIGUOUS"
        prompt = (
            "You are a clinical documentation assistant. Disambiguate the abbreviation strictly from context. "
            "If context is insufficient, output AMBIGUOUS. Respond ONLY with JSON: "
            '{"abbreviation": "...", "expansion": "..." or null, "abstained": true/false}.\n\n'
            f"Context: {context}\nAbbreviation: {abbreviation}\nCandidates: {cand_str}"
        )
        raw = self.generate(prompt, max_new_tokens=128)
        parsed = _extract_json_dict(raw["text"])
        expansion = parsed.get("expansion") if parsed else None
        abstained = bool(parsed.get("abstained", False)) if parsed else False
        if isinstance(expansion, str) and expansion.strip().upper() == "AMBIGUOUS":
            expansion = None
            abstained = True
        return {
            "abbreviation": abbreviation,
            "expansion": expansion,
            "abstained": abstained or (expansion is None),
            "raw_metrics": raw,
        }

    def infer_simplification(self, instructions: str, target_language: str) -> dict[str, Any]:
        prompt = (
            "You are a clinical documentation assistant. Rewrite the clinical instructions into:\n"
            "1) Simple English (~13-year-old reading level)\n"
            f"2) Accurate {target_language} translation\n"
            "Preserve ALL medicine names, dosages, units, frequencies, durations, follow-up dates, and emergency warnings. "
            "Do NOT add new medical facts. Respond ONLY with JSON: "
            '{"simple_english": "...", "translated_text": "..."}.\n\n'
            f"Instructions: {instructions}"
        )
        raw = self.generate(prompt, max_new_tokens=512)
        parsed = _extract_json_dict(raw["text"]) or {}
        return {
            "simple_english": parsed.get("simple_english") or raw["text"],
            "translated_text": parsed.get("translated_text") or "",
            "raw_metrics": raw,
        }

    def status(self) -> dict[str, Any]:
        hw = detect_hardware()
        gpu_mem = hw["gpu_memory_allocated_gb"]
        return {
            "mode": settings.app_mode,
            "offline_mode": settings.offline_mode,
            "base_model_name": settings.base_model_name,
            "base_model_path": settings.base_model_path,
            "base_model_available_locally": self.is_base_model_local(),
            "loaded": self.loaded,
            "active_adapter": self.active_adapter,
            "quantization": self.quantization,
            "device": self.device,
            "gpu_available": hw["gpu_available"],
            "gpu_name": hw["gpu_name"],
            "gpu_memory_allocated_gb": gpu_mem,
            "gpu_memory_requirement_demonstrated": bool(hw["cuda_available"] and gpu_mem is not None and gpu_mem <= 8.0),
            "task1_adapter_available": self.is_adapter_local("task1"),
            "task2_adapter_available": self.is_adapter_local("task2"),
            "notes": (
                "Running in Demo/Rule-Based mode until local model weights are downloaded and loaded."
                if not self.loaded
                else f"Loaded on {self.device} ({self.quantization})"
            ),
        }


def _extract_json_dict(text: str) -> dict[str, Any] | None:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


model_manager = LocalModelManager()
