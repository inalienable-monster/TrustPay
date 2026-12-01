import json
import sys
from pathlib import Path

import joblib
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models_core import (
    NumpyDecisionTreeClassifier,
    NumpyLogisticRegression,
    NumpyRandomForestClassifier,
    NumpyXGBoostClassifier,
    apply_smote,
    compute_classification_metrics,
)


def test_smote_only_oversamples_minority():
    rng = np.random.default_rng(7)
    X = rng.normal(size=(200, 10))
    y = np.array([0] * 190 + [1] * 10, dtype=np.int64)
    X_res, y_res = apply_smote(X, y, sampling_ratio=0.2, random_state=42)
    assert int((y_res == 0).sum()) == 190
    assert int((y_res == 1).sum()) == 38
    assert len(X_res) == 228


def test_all_four_models_fit_predict_and_joblib_roundtrip(tmp_path: Path):
    rng = np.random.default_rng(123)
    X = rng.normal(size=(160, 8))
    y = (X[:, 0] + X[:, 1] > 1.2).astype(np.int64)

    models = [
        NumpyLogisticRegression(epochs=10),
        NumpyDecisionTreeClassifier(max_depth=4, min_samples_leaf=5),
        NumpyRandomForestClassifier(n_estimators=5, max_depth=4, min_samples_leaf=5),
        NumpyXGBoostClassifier(n_estimators=5, max_depth=3, min_child_weight=2.0),
    ]

    for idx, model in enumerate(models):
        model.fit(X, y)
        probs = model.predict_proba(X)[:, 1]
        assert probs.shape == (160,)
        assert np.all((probs >= 0.0) & (probs <= 1.0))

        path = tmp_path / f"model_{idx}.joblib"
        joblib.dump(model, path)
        loaded = joblib.load(path)
        probs_loaded = loaded.predict_proba(X)[:, 1]
        assert np.allclose(probs, probs_loaded)

        metrics = compute_classification_metrics(y, probs, threshold=0.5)
        assert 0.0 <= metrics["pr_auc"] <= 1.0
        assert 0.0 <= metrics["roc_auc"] <= 1.0


def test_saved_production_artifacts_loadable():
    repo_root = Path(__file__).resolve().parent.parent.parent
    model_path = repo_root / "ml" / "artifacts" / "fraud_model.joblib"
    prep_path = repo_root / "ml" / "artifacts" / "preprocessor.joblib"
    meta_path = repo_root / "ml" / "artifacts" / "model_metadata.json"

    assert model_path.exists()
    assert prep_path.exists()
    assert meta_path.exists()

    model = joblib.load(model_path)
    prep = joblib.load(prep_path)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    sample = np.zeros((1, len(meta["feature_columns"])), dtype=np.float64)
    scaled = prep.transform(sample)
    prob = float(model.predict_proba(scaled)[0, 1])
    assert 0.0 <= prob <= 1.0
