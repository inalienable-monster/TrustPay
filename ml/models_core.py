"""Pure-NumPy ML models, fold-safe SMOTE, Stratified K-Fold CV, and metrics.

Designed so TrustPay trains, evaluates, and serves fraud detection models
without compiled .pyd dependencies blocked by Windows Application Control.
All model classes are picklable via joblib for Flask backend inference.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

import numpy as np


# ---------------------------------------------------------------------------
# Cross-Validation & Fold-Only SMOTE
# ---------------------------------------------------------------------------


def stratified_kfold_indices(
    y: np.ndarray, n_splits: int = 3, random_state: int = 42
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Yield (train_idx, val_idx) preserving class proportions in every fold."""
    rng = np.random.default_rng(random_state)
    cls0 = rng.permutation(np.where(y == 0)[0])
    cls1 = rng.permutation(np.where(y == 1)[0])

    folds0 = np.array_split(cls0, n_splits)
    folds1 = np.array_split(cls1, n_splits)

    for k in range(n_splits):
        val_idx = np.concatenate([folds0[k], folds1[k]])
        train_idx = np.concatenate(
            [folds0[i] for i in range(n_splits) if i != k]
            + [folds1[i] for i in range(n_splits) if i != k]
        )
        yield rng.permutation(train_idx), rng.permutation(val_idx)


def apply_smote(
    X: np.ndarray,
    y: np.ndarray,
    sampling_ratio: float = 0.1,
    k_neighbors: int = 5,
    random_state: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """Apply SMOTE strictly on a training fold.

    sampling_ratio: target minority / majority ratio (e.g. 0.1 means minority
    is oversampled to 10% of the majority class count).
    """
    rng = np.random.default_rng(random_state)
    X_min = X[y == 1]
    n_min = len(X_min)
    n_maj = int((y == 0).sum())
    target_min = max(n_min, int(round(n_maj * sampling_ratio)))
    n_synthetic = target_min - n_min
    if n_synthetic <= 0 or n_min < 2:
        return X, y

    k = min(k_neighbors, n_min - 1)
    # Pairwise squared Euclidean distances among minority samples
    sq_norms = np.sum(X_min ** 2, axis=1, keepdims=True)
    dists = sq_norms + sq_norms.T - 2.0 * (X_min @ X_min.T)
    np.fill_diagonal(dists, np.inf)
    nn_indices = np.argpartition(dists, kth=k, axis=1)[:, :k]

    base_idx = rng.integers(0, n_min, size=n_synthetic)
    neighbor_choice = rng.integers(0, k, size=n_synthetic)
    nn_idx = nn_indices[base_idx, neighbor_choice]
    alphas = rng.uniform(0.0, 1.0, size=(n_synthetic, 1))

    X_syn = X_min[base_idx] + alphas * (X_min[nn_idx] - X_min[base_idx])
    y_syn = np.ones(n_synthetic, dtype=y.dtype)

    X_out = np.vstack([X, X_syn])
    y_out = np.concatenate([y, y_syn])
    perm = rng.permutation(len(y_out))
    return X_out[perm], y_out[perm]


# ---------------------------------------------------------------------------
# Evaluation Metrics (Imbalanced Classification)
# ---------------------------------------------------------------------------


def compute_confusion_matrix(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, int]:
    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    tn = int(np.sum((y_true == 0) & (y_pred == 0)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))
    return {"tn": tn, "fp": fp, "fn": fn, "tp": tp}


def compute_classification_metrics(
    y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5
) -> dict[str, float | dict[str, int]]:
    y_pred = (y_prob >= threshold).astype(np.int64)
    cm = compute_confusion_matrix(y_true, y_pred)
    tp, fp, fn = cm["tp"], cm["fp"], cm["fn"]

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (
        (2.0 * precision * recall) / (precision + recall)
        if (precision + recall) > 0
        else 0.0
    )
    roc_auc = compute_roc_auc(y_true, y_prob)
    pr_auc = compute_pr_auc(y_true, y_prob)

    return {
        "threshold": round(float(threshold), 4),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "roc_auc": round(float(roc_auc), 4),
        "pr_auc": round(float(pr_auc), 4),
        "confusion_matrix": cm,
    }


def compute_roc_curve(
    y_true: np.ndarray, y_prob: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    order = np.argsort(-y_prob, kind="mergesort")
    y_sorted = y_true[order]
    n_pos = max(int(y_true.sum()), 1)
    n_neg = max(int((y_true == 0).sum()), 1)

    tps = np.cumsum(y_sorted == 1)
    fps = np.cumsum(y_sorted == 0)
    tpr = np.concatenate([[0.0], tps / n_pos])
    fpr = np.concatenate([[0.0], fps / n_neg])
    return fpr, tpr


def compute_roc_auc(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    fpr, tpr = compute_roc_curve(y_true, y_prob)
    return float(np.trapezoid(tpr, fpr))


def compute_pr_curve(
    y_true: np.ndarray, y_prob: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    order = np.argsort(-y_prob, kind="mergesort")
    y_sorted = y_true[order]
    n_pos = max(int(y_true.sum()), 1)

    tps = np.cumsum(y_sorted == 1)
    fps = np.cumsum(y_sorted == 0)
    precision = tps / np.maximum(tps + fps, 1)
    recall = tps / n_pos

    precision = np.concatenate([[1.0], precision])
    recall = np.concatenate([[0.0], recall])
    return precision, recall


def compute_pr_auc(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    precision, recall = compute_pr_curve(y_true, y_prob)
    return float(np.sum(np.diff(recall) * precision[1:]))


def tune_threshold(
    y_true: np.ndarray, y_prob: np.ndarray
) -> tuple[float, float]:
    """Find probability threshold maximizing F1 on validation probabilities."""
    best_thresh = 0.5
    best_f1 = -1.0
    for thresh in np.linspace(0.05, 0.95, 91):
        y_pred = (y_prob >= thresh).astype(np.int64)
        tp = int(np.sum((y_true == 1) & (y_pred == 1)))
        fp = int(np.sum((y_true == 0) & (y_pred == 1)))
        fn = int(np.sum((y_true == 1) & (y_pred == 0)))
        denom = 2 * tp + fp + fn
        f1 = (2.0 * tp / denom) if denom > 0 else 0.0
        if f1 > best_f1:
            best_f1 = f1
            best_thresh = float(thresh)
    return round(best_thresh, 4), round(best_f1, 4)


# ---------------------------------------------------------------------------
# 1. Logistic Regression (L2-regularized Adam)
# ---------------------------------------------------------------------------


class NumpyLogisticRegression:
    def __init__(
        self,
        c_reg: float = 1.0,
        lr: float = 0.05,
        epochs: int = 25,
        batch_size: int = 4096,
        random_state: int = 42,
    ) -> None:
        self.c_reg = c_reg
        self.lr = lr
        self.epochs = epochs
        self.batch_size = batch_size
        self.random_state = random_state
        self.weights: np.ndarray | None = None
        self.bias: float = 0.0

    @staticmethod
    def _sigmoid(z: np.ndarray) -> np.ndarray:
        z = np.clip(z, -30.0, 30.0)
        return 1.0 / (1.0 + np.exp(-z))

    def fit(self, X: np.ndarray, y: np.ndarray) -> "NumpyLogisticRegression":
        rng = np.random.default_rng(self.random_state)
        n_samples, n_features = X.shape
        self.weights = np.zeros(n_features, dtype=np.float64)
        self.bias = 0.0

        m_w = np.zeros(n_features, dtype=np.float64)
        v_w = np.zeros(n_features, dtype=np.float64)
        m_b = 0.0
        v_b = 0.0
        t = 0
        l2_lambda = 1.0 / max(self.c_reg * n_samples, 1.0)

        for _ in range(self.epochs):
            perm = rng.permutation(n_samples)
            for start in range(0, n_samples, self.batch_size):
                idx = perm[start : start + self.batch_size]
                Xb = X[idx]
                yb = y[idx].astype(np.float64)
                preds = self._sigmoid(Xb @ self.weights + self.bias)
                err = preds - yb
                grad_w = (Xb.T @ err) / len(idx) + l2_lambda * self.weights
                grad_b = float(np.mean(err))

                t += 1
                m_w = 0.9 * m_w + 0.1 * grad_w
                v_w = 0.999 * v_w + 0.001 * (grad_w ** 2)
                m_b = 0.9 * m_b + 0.1 * grad_b
                v_b = 0.999 * v_b + 0.001 * (grad_b ** 2)

                m_w_hat = m_w / (1.0 - 0.9 ** t)
                v_w_hat = v_w / (1.0 - 0.999 ** t)
                m_b_hat = m_b / (1.0 - 0.9 ** t)
                v_b_hat = v_b / (1.0 - 0.999 ** t)

                self.weights -= self.lr * m_w_hat / (np.sqrt(v_w_hat) + 1e-8)
                self.bias -= self.lr * m_b_hat / (np.sqrt(v_b_hat) + 1e-8)

        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        if self.weights is None:
            raise RuntimeError("Model not fitted.")
        p1 = self._sigmoid(X @ self.weights + self.bias)
        return np.column_stack([1.0 - p1, p1])


# ---------------------------------------------------------------------------
# 2. Decision Tree (Gini CART with quantile split candidates for speed)
# ---------------------------------------------------------------------------


@dataclass
class _TreeNode:
    feature_idx: int | None = None
    threshold: float | None = None
    left: "_TreeNode | None" = None
    right: "_TreeNode | None" = None
    prob: float = 0.0


class NumpyDecisionTreeClassifier:
    def __init__(
        self,
        max_depth: int = 6,
        min_samples_leaf: int = 20,
        max_features: int | None = None,
        n_thresholds: int = 24,
        random_state: int = 42,
    ) -> None:
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.max_features = max_features
        self.n_thresholds = n_thresholds
        self.random_state = random_state
        self.root: _TreeNode | None = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> "NumpyDecisionTreeClassifier":
        rng = np.random.default_rng(self.random_state)
        self.root = self._build(X, y, depth=0, rng=rng)
        return self

    def _gini(self, n0: int, n1: int) -> float:
        n = n0 + n1
        if n == 0:
            return 0.0
        p1 = n1 / n
        return 1.0 - p1 * p1 - (1.0 - p1) * (1.0 - p1)

    def _build(
        self, X: np.ndarray, y: np.ndarray, depth: int, rng: np.random.Generator
    ) -> _TreeNode:
        n_samples, n_features = X.shape
        n1 = int(y.sum())
        n0 = n_samples - n1
        prob = n1 / n_samples if n_samples > 0 else 0.0

        if depth >= self.max_depth or n0 == 0 or n1 == 0 or n_samples < 2 * self.min_samples_leaf:
            return _TreeNode(prob=prob)

        feat_indices = (
            rng.choice(n_features, size=self.max_features, replace=False)
            if self.max_features and self.max_features < n_features
            else np.arange(n_features)
        )

        best_gain = 0.0
        best_feat: int | None = None
        best_thresh: float | None = None
        parent_gini = self._gini(n0, n1)
        quantiles = np.linspace(0.05, 0.95, self.n_thresholds)

        for f_idx in feat_indices:
            col = X[:, f_idx]
            sample_col = col[:8192] if len(col) > 8192 else col
            candidates = np.unique(np.quantile(sample_col, quantiles))
            for thresh in candidates:
                left_mask = col <= thresh
                n_left = int(left_mask.sum())
                n_right = n_samples - n_left
                if n_left < self.min_samples_leaf or n_right < self.min_samples_leaf:
                    continue
                l1 = int(y[left_mask].sum())
                r1 = n1 - l1
                g_left = self._gini(n_left - l1, l1)
                g_right = self._gini(n_right - r1, r1)
                weighted_gini = (n_left * g_left + n_right * g_right) / n_samples
                gain = parent_gini - weighted_gini
                if gain > best_gain:
                    best_gain = gain
                    best_feat = int(f_idx)
                    best_thresh = float(thresh)

        if best_feat is None or best_thresh is None:
            return _TreeNode(prob=prob)

        left_mask = X[:, best_feat] <= best_thresh
        return _TreeNode(
            feature_idx=best_feat,
            threshold=best_thresh,
            left=self._build(X[left_mask], y[left_mask], depth + 1, rng),
            right=self._build(X[~left_mask], y[~left_mask], depth + 1, rng),
            prob=prob,
        )

    def _predict_batch(self, node: _TreeNode, X: np.ndarray) -> np.ndarray:
        if node.feature_idx is None or node.threshold is None:
            return np.full(len(X), node.prob, dtype=np.float64)
        out = np.empty(len(X), dtype=np.float64)
        left_mask = X[:, node.feature_idx] <= node.threshold
        if np.any(left_mask) and node.left is not None:
            out[left_mask] = self._predict_batch(node.left, X[left_mask])
        if np.any(~left_mask) and node.right is not None:
            out[~left_mask] = self._predict_batch(node.right, X[~left_mask])
        return out

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        if self.root is None:
            raise RuntimeError("Model not fitted.")
        p1 = self._predict_batch(self.root, X)
        return np.column_stack([1.0 - p1, p1])


# ---------------------------------------------------------------------------
# 3. Random Forest
# ---------------------------------------------------------------------------


class NumpyRandomForestClassifier:
    def __init__(
        self,
        n_estimators: int = 15,
        max_depth: int = 8,
        min_samples_leaf: int = 15,
        random_state: int = 42,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.random_state = random_state
        self.trees: list[NumpyDecisionTreeClassifier] = []

    def fit(self, X: np.ndarray, y: np.ndarray) -> "NumpyRandomForestClassifier":
        rng = np.random.default_rng(self.random_state)
        n_samples, n_features = X.shape
        max_feat = max(1, int(np.sqrt(n_features)))
        self.trees = []

        for i in range(self.n_estimators):
            boot_idx = rng.integers(0, n_samples, size=n_samples)
            tree = NumpyDecisionTreeClassifier(
                max_depth=self.max_depth,
                min_samples_leaf=self.min_samples_leaf,
                max_features=max_feat,
                random_state=self.random_state + i,
            )
            tree.fit(X[boot_idx], y[boot_idx])
            self.trees.append(tree)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        if not self.trees:
            raise RuntimeError("Model not fitted.")
        p1 = np.mean([tree.predict_proba(X)[:, 1] for tree in self.trees], axis=0)
        return np.column_stack([1.0 - p1, p1])


# ---------------------------------------------------------------------------
# 4. XGBoost-style Second-Order Gradient Boosted Trees
# ---------------------------------------------------------------------------


@dataclass
class _XGBNode:
    feature_idx: int | None = None
    threshold: float | None = None
    left: "_XGBNode | None" = None
    right: "_XGBNode | None" = None
    weight: float = 0.0


class NumpyXGBoostClassifier:
    """Second-order gradient boosted decision trees with L2 leaf regularization."""

    def __init__(
        self,
        n_estimators: int = 25,
        learning_rate: float = 0.15,
        max_depth: int = 4,
        reg_lambda: float = 5.0,
        min_child_weight: float = 5.0,
        subsample: float = 0.8,
        colsample_bytree: float = 0.8,
        n_thresholds: int = 24,
        random_state: int = 42,
    ) -> None:
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.reg_lambda = reg_lambda
        self.min_child_weight = min_child_weight
        self.subsample = subsample
        self.colsample_bytree = colsample_bytree
        self.n_thresholds = n_thresholds
        self.random_state = random_state
        self.base_score: float = 0.0
        self.trees: list[_XGBNode] = []

    @staticmethod
    def _sigmoid(z: np.ndarray) -> np.ndarray:
        z = np.clip(z, -30.0, 30.0)
        return 1.0 / (1.0 + np.exp(-z))

    def _build_xgb_tree(
        self,
        X: np.ndarray,
        g: np.ndarray,
        h: np.ndarray,
        depth: int,
        feat_subset: np.ndarray,
    ) -> _XGBNode:
        G_tot = float(np.sum(g))
        H_tot = float(np.sum(h))
        leaf_weight = -G_tot / (H_tot + self.reg_lambda)

        if depth >= self.max_depth or H_tot < 2.0 * self.min_child_weight:
            return _XGBNode(weight=leaf_weight)

        parent_score = (G_tot * G_tot) / (H_tot + self.reg_lambda)
        best_gain = 0.0
        best_feat: int | None = None
        best_thresh: float | None = None
        quantiles = np.linspace(0.05, 0.95, self.n_thresholds)

        for f_idx in feat_subset:
            col = X[:, f_idx]
            sample_col = col[:8192] if len(col) > 8192 else col
            candidates = np.unique(np.quantile(sample_col, quantiles))
            for thresh in candidates:
                left_mask = col <= thresh
                H_L = float(np.sum(h[left_mask]))
                H_R = H_tot - H_L
                if H_L < self.min_child_weight or H_R < self.min_child_weight:
                    continue
                G_L = float(np.sum(g[left_mask]))
                G_R = G_tot - G_L
                gain = 0.5 * (
                    (G_L * G_L) / (H_L + self.reg_lambda)
                    + (G_R * G_R) / (H_R + self.reg_lambda)
                    - parent_score
                )
                if gain > best_gain:
                    best_gain = gain
                    best_feat = int(f_idx)
                    best_thresh = float(thresh)

        if best_feat is None or best_thresh is None:
            return _XGBNode(weight=leaf_weight)

        left_mask = X[:, best_feat] <= best_thresh
        return _XGBNode(
            feature_idx=best_feat,
            threshold=best_thresh,
            left=self._build_xgb_tree(
                X[left_mask], g[left_mask], h[left_mask], depth + 1, feat_subset
            ),
            right=self._build_xgb_tree(
                X[~left_mask], g[~left_mask], h[~left_mask], depth + 1, feat_subset
            ),
            weight=leaf_weight,
        )

    def _predict_tree(self, node: _XGBNode, X: np.ndarray) -> np.ndarray:
        if node.feature_idx is None or node.threshold is None:
            return np.full(len(X), node.weight, dtype=np.float64)
        out = np.empty(len(X), dtype=np.float64)
        left_mask = X[:, node.feature_idx] <= node.threshold
        if np.any(left_mask) and node.left is not None:
            out[left_mask] = self._predict_tree(node.left, X[left_mask])
        if np.any(~left_mask) and node.right is not None:
            out[~left_mask] = self._predict_tree(node.right, X[~left_mask])
        return out

    def fit(self, X: np.ndarray, y: np.ndarray) -> "NumpyXGBoostClassifier":
        rng = np.random.default_rng(self.random_state)
        n_samples, n_features = X.shape
        pos_rate = np.clip(float(np.mean(y)), 1e-6, 1.0 - 1e-6)
        self.base_score = float(np.log(pos_rate / (1.0 - pos_rate)))
        raw_preds = np.full(n_samples, self.base_score, dtype=np.float64)
        self.trees = []

        n_sub = max(1, int(round(n_samples * self.subsample)))
        n_col = max(1, int(round(n_features * self.colsample_bytree)))

        for _ in range(self.n_estimators):
            probs = self._sigmoid(raw_preds)
            g = probs - y
            h = np.maximum(probs * (1.0 - probs), 1e-6)

            row_idx = (
                rng.choice(n_samples, size=n_sub, replace=False)
                if n_sub < n_samples
                else np.arange(n_samples)
            )
            feat_idx = (
                rng.choice(n_features, size=n_col, replace=False)
                if n_col < n_features
                else np.arange(n_features)
            )

            tree = self._build_xgb_tree(
                X[row_idx], g[row_idx], h[row_idx], depth=0, feat_subset=feat_idx
            )
            self.trees.append(tree)
            raw_preds += self.learning_rate * self._predict_tree(tree, X)

        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        raw_preds = np.full(len(X), self.base_score, dtype=np.float64)
        for tree in self.trees:
            raw_preds += self.learning_rate * self._predict_tree(tree, X)
        p1 = self._sigmoid(raw_preds)
        return np.column_stack([1.0 - p1, p1])
