"""Reusable preprocessing pipeline for TrustPay.

Key guarantees:
1. Removes exact duplicate rows BEFORE splitting so identical rows never leak
   across train and test sets.
2. Performs a stratified 80/20 train-test split preserving the original fraud
   distribution in both splits.
3. Fits RobustScaler (median / IQR) on Time and Amount ONLY on the training split.
4. Never applies SMOTE before train-test splitting; test distribution remains unchanged.
5. Saves preprocessing configuration and fitted parameters for backend reuse.
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = REPO_ROOT / "data" / "raw" / "creditcard.csv"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
ARTIFACTS_DIR = REPO_ROOT / "ml" / "artifacts"
EDA_DIR = REPO_ROOT / "data" / "reports" / "eda"

FEATURE_COLUMNS = ["Time", *[f"V{i}" for i in range(1, 29)], "Amount"]
SCALED_COLUMNS = ["Time", "Amount"]


@dataclass
class RobustScalerParams:
    median: float
    iqr: float


class TrustPayPreprocessor:
    """Deterministic, leakage-free preprocessor reusable by training and backend API."""

    def __init__(self, scaled_columns: list[str] | None = None) -> None:
        self.feature_columns = list(FEATURE_COLUMNS)
        self.scaled_columns = list(scaled_columns or SCALED_COLUMNS)
        self.params: dict[str, RobustScalerParams] = {}
        self.is_fitted = False

    def fit(self, X_train: np.ndarray) -> "TrustPayPreprocessor":
        self.params = {}
        for col in self.scaled_columns:
            idx = self.feature_columns.index(col)
            values = X_train[:, idx]
            med = float(np.median(values))
            q75 = float(np.percentile(values, 75))
            q25 = float(np.percentile(values, 25))
            iqr = q75 - q25
            if iqr == 0.0:
                iqr = 1.0
            self.params[col] = RobustScalerParams(median=med, iqr=iqr)
        self.is_fitted = True
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        if not self.is_fitted:
            raise RuntimeError("TrustPayPreprocessor must be fitted before transform().")
        out = np.array(X, dtype=np.float64, copy=True)
        for col, stats in self.params.items():
            idx = self.feature_columns.index(col)
            out[:, idx] = (out[:, idx] - stats.median) / stats.iqr
        return out

    def transform_record(self, record: dict[str, float]) -> np.ndarray:
        """Transform a single transaction dict into a (1, 30) float64 feature vector."""
        row = [float(record[col]) for col in self.feature_columns]
        return self.transform(np.asarray([row], dtype=np.float64))

    def to_config_dict(self) -> dict[str, Any]:
        return {
            "feature_columns": self.feature_columns,
            "scaled_columns": self.scaled_columns,
            "scaler_type": "RobustScaler (median / IQR, fitted on train split only)",
            "params": {k: asdict(v) for k, v in self.params.items()},
        }

    def save(self, config_path: Path, joblib_path: Path) -> None:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(
            json.dumps(self.to_config_dict(), indent=2), encoding="utf-8"
        )
        joblib.dump(self, joblib_path)

    @classmethod
    def load(cls, joblib_path: Path) -> "TrustPayPreprocessor":
        return joblib.load(joblib_path)

    @classmethod
    def from_config_json(cls, config_path: Path) -> "TrustPayPreprocessor":
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        inst = cls(scaled_columns=cfg["scaled_columns"])
        inst.feature_columns = list(cfg["feature_columns"])
        inst.params = {
            k: RobustScalerParams(median=v["median"], iqr=v["iqr"])
            for k, v in cfg["params"].items()
        }
        inst.is_fitted = True
        return inst


def load_deduplicated_dataset(csv_path: Path = RAW_CSV) -> tuple[np.ndarray, np.ndarray, dict[str, int]]:
    """Load creditcard.csv and remove exact duplicate rows."""
    seen: set[tuple[str, ...]] = set()
    rows: list[list[float]] = []
    labels: list[int] = []
    raw_count = 0
    dup_count = 0

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        expected = [*FEATURE_COLUMNS, "Class"]
        if header != expected:
            raise ValueError(f"Unexpected header: {header}")

        for raw_row in reader:
            raw_count += 1
            key = tuple(raw_row)
            if key in seen:
                dup_count += 1
                continue
            seen.add(key)
            rows.append([float(v) for v in raw_row[:-1]])
            labels.append(int(float(raw_row[-1])))

    X = np.asarray(rows, dtype=np.float64)
    y = np.asarray(labels, dtype=np.int64)
    stats = {
        "raw_rows": raw_count,
        "duplicates_removed": dup_count,
        "deduplicated_rows": len(labels),
    }
    return X, y, stats


def stratified_train_test_split(
    X: np.ndarray,
    y: np.ndarray,
    test_size: float = 0.2,
    random_state: int = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Deterministic stratified split preserving class proportions."""
    rng = np.random.default_rng(random_state)
    train_indices: list[np.ndarray] = []
    test_indices: list[np.ndarray] = []

    for cls in (0, 1):
        cls_idx = np.where(y == cls)[0]
        shuffled = rng.permutation(cls_idx)
        n_test = int(round(len(shuffled) * test_size))
        test_indices.append(shuffled[:n_test])
        train_indices.append(shuffled[n_test:])

    train_idx = rng.permutation(np.concatenate(train_indices))
    test_idx = rng.permutation(np.concatenate(test_indices))
    return X[train_idx], X[test_idx], y[train_idx], y[test_idx]


def run_preprocessing(test_size: float = 0.2, random_state: int = 42) -> dict[str, Any]:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    EDA_DIR.mkdir(parents=True, exist_ok=True)

    X, y, dedup_stats = load_deduplicated_dataset()
    X_train_raw, X_test_raw, y_train, y_test = stratified_train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )

    preprocessor = TrustPayPreprocessor()
    preprocessor.fit(X_train_raw)

    X_train = preprocessor.transform(X_train_raw)
    X_test = preprocessor.transform(X_test_raw)

    np.savez_compressed(PROCESSED_DIR / "train.npz", X=X_train, y=y_train)
    np.savez_compressed(PROCESSED_DIR / "test.npz", X=X_test, y=y_test)

    config_path = ARTIFACTS_DIR / "preprocessing_config.json"
    joblib_path = ARTIFACTS_DIR / "preprocessor.joblib"
    preprocessor.save(config_path=config_path, joblib_path=joblib_path)

    summary = {
        **dedup_stats,
        "test_size": test_size,
        "random_state": random_state,
        "smote_applied": False,
        "train_split": {
            "rows": int(len(y_train)),
            "genuine_0": int((y_train == 0).sum()),
            "fraud_1": int((y_train == 1).sum()),
            "fraud_rate_percent": round(float((y_train == 1).mean() * 100), 4),
        },
        "test_split": {
            "rows": int(len(y_test)),
            "genuine_0": int((y_test == 0).sum()),
            "fraud_1": int((y_test == 1).sum()),
            "fraud_rate_percent": round(float((y_test == 1).mean() * 100), 4),
        },
        "scaler_config": preprocessor.to_config_dict(),
        "artifacts": {
            "train_npz": "data/processed/train.npz",
            "test_npz": "data/processed/test.npz",
            "config_json": "ml/artifacts/preprocessing_config.json",
            "preprocessor_joblib": "ml/artifacts/preprocessor.joblib",
        },
    }
    (EDA_DIR / "preprocessing_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    import sys

    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from ml.preprocess import run_preprocessing as _run_preprocessing

    result = _run_preprocessing()
    print(json.dumps(result, indent=2))
