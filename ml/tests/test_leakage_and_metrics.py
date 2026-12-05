import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "ml"))

from ml.models_core import compute_classification_metrics  # noqa: E402


def test_zero_train_test_row_overlap_no_leakage():
    train_npz = REPO_ROOT / "data" / "processed" / "train.npz"
    test_npz = REPO_ROOT / "data" / "processed" / "test.npz"
    assert train_npz.exists() and test_npz.exists()

    X_train = np.load(train_npz)["X"]
    X_test = np.load(test_npz)["X"]

    train_hashes = {row.tobytes() for row in X_train}
    test_hashes = {row.tobytes() for row in X_test}
    overlap = train_hashes & test_hashes
    assert len(overlap) == 0, f"Found {len(overlap)} overlapping rows between train and test!"


def test_model_metadata_metrics_and_confusion_matrix_consistency():
    meta_path = REPO_ROOT / "ml" / "artifacts" / "model_metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    tm = meta["selected_model_test_metrics"]
    cm = tm["confusion_matrix"]
    total = cm["tn"] + cm["fp"] + cm["fn"] + cm["tp"]
    assert total == meta["test_set_rows"]
    assert cm["tp"] + cm["fn"] == meta["test_set_fraud_count"]
    assert 0.0 <= tm["precision"] <= 1.0
    assert 0.0 <= tm["recall"] <= 1.0
    assert 0.0 <= tm["f1"] <= 1.0
    assert 0.0 <= tm["roc_auc"] <= 1.0
    assert 0.0 <= tm["pr_auc"] <= 1.0


def test_compute_classification_metrics_exactness():
    y_true = np.array([0, 0, 1, 1], dtype=np.int64)
    y_prob = np.array([0.1, 0.4, 0.8, 0.9], dtype=np.float64)
    m = compute_classification_metrics(y_true, y_prob, threshold=0.5)
    assert m["confusion_matrix"] == {"tn": 2, "fp": 0, "fn": 0, "tp": 2}
    assert m["precision"] == 1.0
    assert m["recall"] == 1.0
    assert m["f1"] == 1.0
