"""Dataset Management Module for Clinical Assist AI.

Records dataset provenance (name, source URL, download date, version, licence,
processing steps, record counts, duplicates removed) and generates/downloads
permitted public datasets without scraping restricted or paywalled sources.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASETS_DIR = PROJECT_ROOT / "datasets"
METADATA_FILE = DATASETS_DIR / "metadata" / "dataset_registry.json"


DEFAULT_DATASET_SOURCES: list[dict[str, Any]] = [
    {
        "id": "medal",
        "name": "MeDAL (Medical Abbreviation Disambiguation)",
        "task": "Task 1: Contextual Abbreviation Resolution",
        "source_url": "https://huggingface.co/datasets/medal",
        "version": "1.0",
        "licence": "CC-BY-4.0 / Research Use (verify upstream)",
        "download_status": "not_downloaded",
        "download_date": None,
        "processing_steps": [],
        "original_records": 0,
        "cleaned_records": 0,
        "duplicates_removed": 0,
        "notes": "Primary dataset for contextual biomedical abbreviation disambiguation.",
    },
    {
        "id": "indian_clinical_100",
        "name": "Indian Clinical Shorthand Test Set (100 items)",
        "task": "Task 1: Indian Clinical Abbreviation Evaluation",
        "source_url": "local://datasets/custom_indian_test/indian_clinical_abbreviations_100.json",
        "version": "1.0",
        "licence": "CC-BY-4.0 (Synthetic / Publicly Constructed)",
        "download_status": "ready",
        "download_date": None,
        "processing_steps": ["manually_authored_synthetic_indian_clinical_cases"],
        "original_records": 100,
        "cleaned_records": 100,
        "duplicates_removed": 0,
        "notes": "100-item synthetic Indian clinical shorthand test set (OD, BD, TDS, QID, HS, SOS, PRN, SOB, H/O, C/O, R/V, DM2, BP, HR, PT, etc.).",
    },
    {
        "id": "mtsamples",
        "name": "MTSamples De-identified Transcriptions",
        "task": "Task 2: Clinical Instruction Simplification",
        "source_url": "https://www.kaggle.com/datasets/tboyle10/medicaltranscriptions",
        "version": "kaggle-public",
        "licence": "CC0 / Public Domain (verify Kaggle dataset licence)",
        "download_status": "not_downloaded",
        "download_date": None,
        "processing_steps": [],
        "original_records": 0,
        "cleaned_records": 0,
        "duplicates_removed": 0,
        "notes": "De-identified medical transcription samples; download via Kaggle API or manual CSV placement in datasets/raw/mtsamples.csv.",
    },
    {
        "id": "medmcqa",
        "name": "MedMCQA (Indian Medical Terminology Reference)",
        "task": "Supporting Indian Medical Terminology & Evaluation",
        "source_url": "https://huggingface.co/datasets/openlifescienceai/medmcqa",
        "version": "1.0",
        "licence": "MIT",
        "download_status": "not_downloaded",
        "download_date": None,
        "processing_steps": [],
        "original_records": 0,
        "cleaned_records": 0,
        "duplicates_removed": 0,
        "notes": "Indian medical entrance exam terminology reference.",
    },
    {
        "id": "bilingual_synthetic_task2",
        "name": "Synthetic Bilingual Discharge Instructions (EN/BN/HI)",
        "task": "Task 2: Simplification & Bengali/Hindi Translation",
        "source_url": "local://datasets/processed/synthetic_task2_samples.jsonl",
        "version": "1.0",
        "licence": "CC-BY-4.0 (Synthetic)",
        "download_status": "ready",
        "download_date": None,
        "processing_steps": ["synthetic_clinical_instruction_pair_generation"],
        "original_records": 12,
        "cleaned_records": 12,
        "duplicates_removed": 0,
        "notes": "Verified synthetic starter pairs for testing, evaluation, and bilingual pipeline validation.",
    },
    {
        "id": "public_terminology_refs",
        "name": "Public Terminology References (ICD-10, RxNorm, WHO, ICMR, MoHFW)",
        "task": "Reference & Safety Validation",
        "source_url": "https://www.who.int/standards/classifications/classification-of-diseases",
        "version": "reference",
        "licence": "Public / WHO / ICMR / MoHFW",
        "download_status": "reference_only",
        "download_date": None,
        "processing_steps": [],
        "original_records": 0,
        "cleaned_records": 0,
        "duplicates_removed": 0,
        "notes": "Public clinical terminology standards.",
    },
]


def load_registry() -> list[dict[str, Any]]:
    """Load dataset registry metadata, initializing defaults if missing."""
    METADATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not METADATA_FILE.exists():
        save_registry(DEFAULT_DATASET_SOURCES)
        return list(DEFAULT_DATASET_SOURCES)
    with METADATA_FILE.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, list) else list(DEFAULT_DATASET_SOURCES)


def save_registry(entries: list[dict[str, Any]]) -> None:
    METADATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with METADATA_FILE.open("w", encoding="utf-8") as fh:
        json.dump(entries, fh, indent=2, ensure_ascii=False)


def update_dataset_entry(dataset_id: str, **updates: Any) -> dict[str, Any] | None:
    entries = load_registry()
    updated = None
    for item in entries:
        if item.get("id") == dataset_id:
            item.update(updates)
            if "download_date" in updates and updates["download_date"] == "now":
                item["download_date"] = datetime.now(timezone.utc).isoformat()
            updated = item
            break
    if updated is not None:
        save_registry(entries)
    return updated


def download_hf_dataset(dataset_id: str, hf_name: str, split: str = "train", max_samples: int = 5000) -> dict[str, Any]:
    """Download a permitted Hugging Face dataset to datasets/raw/ when online."""
    from datasets import load_dataset  # lazy import

    raw_dir = DATASETS_DIR / "raw" / dataset_id
    raw_dir.mkdir(parents=True, exist_ok=True)

    ds = load_dataset(hf_name, split=split)
    total = len(ds)
    if max_samples and total > max_samples:
        ds = ds.select(range(max_samples))

    out_path = raw_dir / f"{split}.jsonl"
    ds.to_json(str(out_path), orient="records", lines=True, force_ascii=False)

    update_dataset_entry(
        dataset_id,
        download_status="downloaded",
        download_date=datetime.now(timezone.utc).isoformat(),
        original_records=len(ds),
        processing_steps=[f"downloaded_hf_split:{split}_limit:{len(ds)}"],
    )
    return {"dataset_id": dataset_id, "path": str(out_path), "records": len(ds), "total_upstream": total}
