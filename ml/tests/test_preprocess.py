import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from preprocess import FEATURE_COLUMNS, TrustPayPreprocessor, stratified_train_test_split


def test_stratified_split_preserves_ratio():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(1000, 30))
    y = np.array([0] * 980 + [1] * 20, dtype=np.int64)

    X_train, X_test, y_train, y_test = stratified_train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    assert len(X_train) == 800
    assert len(X_test) == 200
    assert int((y_train == 1).sum()) == 16
    assert int((y_test == 1).sum()) == 4


def test_preprocessor_fits_only_on_train_and_transforms_record(tmp_path: Path):
    X_train = np.zeros((10, 30), dtype=np.float64)
    X_train[:, 0] = np.arange(10, dtype=np.float64)  # Time
    X_train[:, 29] = np.arange(10, 20, dtype=np.float64)  # Amount

    prep = TrustPayPreprocessor().fit(X_train)
    assert prep.is_fitted
    assert prep.params["Time"].median == 4.5
    assert prep.params["Amount"].median == 14.5

    cfg_path = tmp_path / "preprocessing_config.json"
    jb_path = tmp_path / "preprocessor.joblib"
    prep.save(cfg_path, jb_path)
    loaded = TrustPayPreprocessor.load(jb_path)

    record = {col: 0.0 for col in FEATURE_COLUMNS}
    record["Time"] = 4.5
    record["Amount"] = 14.5
    vec = loaded.transform_record(record)
    assert vec.shape == (1, 30)
    assert vec[0, 0] == 0.0
    assert vec[0, 29] == 0.0
