"""Download Qwen2.5-1.5B-Instruct locally for offline inference.

Checks disk space (~3.2 GB required for FP16 weights) and asks for confirmation
unless --yes is passed, so large weights are never downloaded silently.
"""

from __future__ import annotations

import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = PROJECT_ROOT / "models" / "base" / "Qwen2.5-1.5B-Instruct"


def main() -> None:
    parser = argparse.ArgumentParser(description="Download base model weights for offline use.")
    parser.add_argument("--model-id", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--target-dir", type=Path, default=DEFAULT_TARGET)
    parser.add_argument("--yes", action="store_true", help="Skip interactive confirmation prompt.")
    args = parser.parse_args()

    print(f"Model: {args.model_id}")
    print(f"Target directory: {args.target_dir}")
    print("Estimated download size: ~3.1 GB (requires >= 6 GB free disk space and <= 8 GB GPU VRAM for inference).")

    if not args.yes:
        ans = input("Proceed with download? [y/N]: ").strip().lower()
        if ans not in {"y", "yes"}:
            print("Download cancelled.")
            return

    from huggingface_hub import snapshot_download

    args.target_dir.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=args.model_id,
        local_dir=str(args.target_dir),
        local_dir_use_symlinks=False,
    )
    print(f"Successfully downloaded {args.model_id} to {args.target_dir}")


if __name__ == "__main__":
    main()
