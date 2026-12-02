"""Preprocessing pipeline: cleaning, normalization, deduplication, splitting, and contamination checks."""

from __future__ import annotations

import hashlib
import random
import re
import unicodedata
from dataclasses import dataclass
from typing import Any


def normalize_text(text: str) -> str:
    """Normalize Unicode, collapse whitespace, and strip leading/trailing spaces."""
    normalized = unicodedata.normalize("NFKC", text or "")
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def text_fingerprint(text: str) -> str:
    """Exact-match SHA-256 fingerprint on lowercased normalized text."""
    return hashlib.sha256(normalize_text(text).lower().encode("utf-8")).hexdigest()


def jaccard_similarity(a: str, b: str) -> float:
    """Token-level Jaccard similarity for near-duplicate and contamination checks."""
    tokens_a = set(re.findall(r"\w+", normalize_text(a).lower()))
    tokens_b = set(re.findall(r"\w+", normalize_text(b).lower()))
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


@dataclass
class CleaningReport:
    original_count: int
    cleaned_count: int
    exact_duplicates_removed: int
    near_duplicates_removed: int
    flagged_for_review: int


def clean_and_deduplicate(
    records: list[dict[str, Any]],
    text_key: str = "context",
    near_dup_threshold: float = 0.92,
) -> tuple[list[dict[str, Any]], CleaningReport]:
    """Clean records, remove exact/near duplicates, and flag incomplete records for review.

    Never silently discards ambiguous or incomplete clinical instructions; marks them
    with `needs_review=True`.
    """
    seen_hashes: set[str] = set()
    cleaned: list[dict[str, Any]] = []
    exact_dups = 0
    near_dups = 0
    flagged = 0

    for rec in records:
        item = dict(rec)
        raw_text = str(item.get(text_key, ""))
        norm = normalize_text(raw_text)
        item[text_key] = norm

        # Flag short/incomplete or ambiguous records rather than silently dropping them
        if len(norm.split()) < 4:
            item["needs_review"] = True
            item["review_reason"] = "short_or_incomplete_text"
            flagged += 1
        else:
            item.setdefault("needs_review", False)

        fp = text_fingerprint(norm)
        if fp in seen_hashes:
            exact_dups += 1
            continue

        is_near_dup = False
        # Compare against recent window for O(N * W) speed on large sets
        for prev in cleaned[-200:]:
            if jaccard_similarity(norm, str(prev.get(text_key, ""))) >= near_dup_threshold:
                is_near_dup = True
                break
        if is_near_dup:
            near_dups += 1
            continue

        seen_hashes.add(fp)
        cleaned.append(item)

    report = CleaningReport(
        original_count=len(records),
        cleaned_count=len(cleaned),
        exact_duplicates_removed=exact_dups,
        near_duplicates_removed=near_dups,
        flagged_for_review=flagged,
    )
    return cleaned, report


def split_dataset(
    records: list[dict[str, Any]],
    train_ratio: float = 0.8,
    val_ratio: float = 0.1,
    seed: int = 42,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Deterministically split records into train, validation, and test sets."""
    rng = random.Random(seed)
    shuffled = list(records)
    rng.shuffle(shuffled)
    n = len(shuffled)
    n_train = int(n * train_ratio)
    n_val = int(n * val_ratio)
    return shuffled[:n_train], shuffled[n_train : n_train + n_val], shuffled[n_train + n_val :]


def check_contamination(
    train_records: list[dict[str, Any]],
    test_records: list[dict[str, Any]],
    text_key: str = "context",
    near_threshold: float = 0.85,
) -> dict[str, Any]:
    """Detect exact and near-duplicate leakage between train and test splits."""
    train_hashes = {text_fingerprint(str(r.get(text_key, ""))) for r in train_records}
    exact_matches = 0
    near_matches = 0
    contaminated_indices: list[int] = []

    train_texts = [str(r.get(text_key, "")) for r in train_records[:2000]]
    for idx, test_rec in enumerate(test_records):
        t_text = str(test_rec.get(text_key, ""))
        if text_fingerprint(t_text) in train_hashes:
            exact_matches += 1
            contaminated_indices.append(idx)
            continue
        for tr_text in train_texts:
            if jaccard_similarity(t_text, tr_text) >= near_threshold:
                near_matches += 1
                contaminated_indices.append(idx)
                break

    return {
        "train_size": len(train_records),
        "test_size": len(test_records),
        "exact_leakage_count": exact_matches,
        "near_leakage_count": near_matches,
        "contaminated_indices": contaminated_indices,
        "clean": exact_matches == 0 and near_matches == 0,
    }
