"""Reproducible dataset acquisition script for TrustPay.

Primary dataset: ULB Credit Card Fraud Detection (mlg-ulb/creditcardfraud)
Optional dataset: PaySim Mobile Money (ealaxi/paysim1)

Credentials are never stored in this repository. Configure Kaggle authentication
via ~/.kaggle/kaggle.json or environment variables (KAGGLE_USERNAME & KAGGLE_KEY,
or KAGGLE_API_TOKEN) before running if public unauthenticated download is blocked.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import zipfile
from pathlib import Path

import kagglehub

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = REPO_ROOT / "data" / "raw"

PRIMARY_HANDLE = "mlg-ulb/creditcardfraud"
PRIMARY_FILENAME = "creditcard.csv"

OPTIONAL_PAYSIM_HANDLE = "ealaxi/paysim1"


def _copy_or_extract_csv(source_dir: Path, target_dir: Path, expected_name: str | None = None) -> list[Path]:
    target_dir.mkdir(parents=True, exist_ok=True)
    copied: list[Path] = []

    for item in source_dir.rglob("*"):
        if item.is_file() and item.suffix.lower() == ".zip":
            with zipfile.ZipFile(item, "r") as zf:
                zf.extractall(source_dir)

    for item in source_dir.rglob("*.csv"):
        if expected_name and item.name != expected_name:
            continue
        dest = target_dir / item.name
        shutil.copy2(item, dest)
        copied.append(dest)

    return copied


def download_dataset(handle: str, expected_csv: str | None = None) -> list[Path]:
    print(f"[download] Requesting dataset '{handle}' via kagglehub...")
    cached_path = Path(kagglehub.dataset_download(handle))
    print(f"[download] Cached path: {cached_path}")

    if cached_path.is_file() and cached_path.suffix.lower() == ".csv":
        RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
        dest = RAW_DATA_DIR / cached_path.name
        shutil.copy2(cached_path, dest)
        return [dest]

    copied = _copy_or_extract_csv(cached_path, RAW_DATA_DIR, expected_name=expected_csv)
    if not copied and expected_csv:
        raise FileNotFoundError(
            f"Expected '{expected_csv}' in downloaded dataset '{handle}' at {cached_path}."
        )
    return copied


def main() -> int:
    parser = argparse.ArgumentParser(description="Download TrustPay datasets via KaggleHub.")
    parser.add_argument(
        "--include-paysim",
        action="store_true",
        help="Also download optional PaySim Mobile Money dataset (ealaxi/paysim1).",
    )
    args = parser.parse_args()

    try:
        primary_files = download_dataset(PRIMARY_HANDLE, expected_csv=PRIMARY_FILENAME)
        for path in primary_files:
            print(f"[ok] Stored primary dataset: {path}")

        if args.include_paysim:
            paysim_files = download_dataset(OPTIONAL_PAYSIM_HANDLE)
            for path in paysim_files:
                print(f"[ok] Stored optional PaySim dataset: {path}")

        return 0
    except Exception as exc:
        print(f"[error] Dataset acquisition failed: {exc}", file=sys.stderr)
        print(
            "[hint] If Kaggle authentication is required, configure ~/.kaggle/kaggle.json "
            "or set KAGGLE_USERNAME and KAGGLE_KEY (or KAGGLE_API_TOKEN) outside the repository.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
