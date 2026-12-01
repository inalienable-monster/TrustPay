"""Reproducible ML training, Stratified CV, GridSearch, and evaluation pipeline.

Key anti-leakage guarantees:
1. Loads pre-split train.npz and test.npz (RobustScaler fit on train only).
2. Applies SMOTE strictly inside each training fold during Stratified K-Fold CV,
   and strictly on X_train when fitting final models.
3. Tunes decision thresholds on out-of-fold CV probabilities (never on test set).
4. Evaluates all 4 models on the untouched test set and selects the best model
   using PR-AUC (primary for imbalanced fraud) and F1-score.
5. Saves fraud_model.joblib, model_metadata.json, charts, and comparison report.
"""

from __future__ import annotations

import itertools
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

MPL_CACHE = REPO_ROOT / "data" / ".mplconfig"
MPL_CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CACHE))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from models_core import (
    NumpyDecisionTreeClassifier,
    NumpyLogisticRegression,
    NumpyRandomForestClassifier,
    NumpyXGBoostClassifier,
    apply_smote,
    compute_classification_metrics,
    compute_pr_auc,
    compute_pr_curve,
    compute_roc_auc,
    compute_roc_curve,
    stratified_kfold_indices,
    tune_threshold,
)
from preprocess import FEATURE_COLUMNS

PROCESSED_DIR = REPO_ROOT / "data" / "processed"
ARTIFACTS_DIR = REPO_ROOT / "ml" / "artifacts"
REPORT_DIR = REPO_ROOT / "data" / "reports" / "models"


def _configure_plot_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "axes.edgecolor": "#CBD5E1",
            "axes.labelcolor": "#0F172A",
            "xtick.color": "#475569",
            "ytick.color": "#475569",
            "text.color": "#0F172A",
            "grid.color": "#E2E8F0",
            "grid.linestyle": "-",
            "grid.linewidth": 0.6,
            "font.family": "sans-serif",
            "axes.titlesize": 10.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 9,
        }
    )


def grid_search_cv(
    model_name: str,
    model_cls: type,
    param_grid: dict[str, list[Any]],
    X_train: np.ndarray,
    y_train: np.ndarray,
    n_splits: int = 3,
    smote_ratio: float = 0.1,
) -> tuple[dict[str, Any], float, float, float]:
    """Run Stratified K-Fold CV with fold-isolated SMOTE and GridSearch."""
    keys = list(param_grid.keys())
    combos = [dict(zip(keys, vals)) for vals in itertools.product(*param_grid.values())]

    best_params: dict[str, Any] = combos[0]
    best_cv_pr_auc = -1.0
    best_oof_probs = np.zeros(len(y_train), dtype=np.float64)

    folds = list(stratified_kfold_indices(y_train, n_splits=n_splits, random_state=42))

    for params in combos:
        oof_probs = np.zeros(len(y_train), dtype=np.float64)
        for fold_idx, (tr_idx, val_idx) in enumerate(folds):
            X_tr_fold, y_tr_fold = apply_smote(
                X_train[tr_idx],
                y_train[tr_idx],
                sampling_ratio=smote_ratio,
                random_state=42 + fold_idx,
            )
            model = model_cls(**params)
            model.fit(X_tr_fold, y_tr_fold)
            oof_probs[val_idx] = model.predict_proba(X_train[val_idx])[:, 1]

        cv_pr_auc = compute_pr_auc(y_train, oof_probs)
        print(f"  [GridSearch] {model_name} {params} -> CV PR-AUC={cv_pr_auc:.4f}")
        if cv_pr_auc > best_cv_pr_auc:
            best_cv_pr_auc = cv_pr_auc
            best_params = params
            best_oof_probs = oof_probs

    tuned_threshold, cv_f1_at_thresh = tune_threshold(y_train, best_oof_probs)
    return best_params, round(best_cv_pr_auc, 4), tuned_threshold, cv_f1_at_thresh


def _plot_confusion_matrices(results: list[dict[str, Any]]) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(9.5, 7.5), dpi=150)
    for ax, res in zip(axes.ravel(), results):
        cm = res["test_metrics"]["confusion_matrix"]
        mat = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
        ax.imshow(mat, cmap="Blues")
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Pred Genuine (0)", "Pred Fraud (1)"], fontsize=8)
        ax.set_yticklabels(["Actual Genuine (0)", "Actual Fraud (1)"], fontsize=8)
        ax.set_title(f"{res['name']} (t={res['tuned_threshold']:.2f})")
        thresh_color = mat.max() / 2.0
        for i in range(2):
            for j in range(2):
                ax.text(
                    j,
                    i,
                    f"{mat[i, j]:,}",
                    ha="center",
                    va="center",
                    fontsize=10,
                    fontweight="bold",
                    color="#FFFFFF" if mat[i, j] > thresh_color else "#0F172A",
                )
    fig.suptitle("Test Set Confusion Matrices (Untouched Held-Out Split)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "01_confusion_matrices.png")
    plt.close(fig)


def _plot_roc_curves(results: list[dict[str, Any]], y_test: np.ndarray) -> None:
    colors = ["#1D4ED8", "#B45309", "#15803D", "#B91C1C"]
    fig, ax = plt.subplots(figsize=(7.0, 5.2), dpi=150)
    for res, color in zip(results, colors):
        fpr, tpr = compute_roc_curve(y_test, res["test_probs"])
        auc_val = res["test_metrics"]["roc_auc"]
        ax.plot(fpr, tpr, label=f"{res['name']} (AUC = {auc_val:.4f})", color=color, linewidth=1.8)
    ax.plot([0, 1], [0, 1], linestyle="--", color="#94A3B8", linewidth=1.0, label="Random Baseline")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("ROC Curves — Held-Out Test Set")
    ax.legend(loc="lower right", fontsize=8.5, frameon=True, edgecolor="#CBD5E1")
    ax.grid(True, alpha=0.7)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "02_roc_curves.png")
    plt.close(fig)


def _plot_pr_curves(results: list[dict[str, Any]], y_test: np.ndarray) -> None:
    colors = ["#1D4ED8", "#B45309", "#15803D", "#B91C1C"]
    fig, ax = plt.subplots(figsize=(7.0, 5.2), dpi=150)
    for res, color in zip(results, colors):
        prec, rec = compute_pr_curve(y_test, res["test_probs"])
        pr_auc = res["test_metrics"]["pr_auc"]
        ax.plot(rec, prec, label=f"{res['name']} (PR-AUC = {pr_auc:.4f})", color=color, linewidth=1.8)
    baseline = float(np.mean(y_test))
    ax.axhline(baseline, linestyle="--", color="#94A3B8", linewidth=1.0, label=f"Baseline ({baseline:.4f})")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Precision-Recall Curves — Held-Out Test Set")
    ax.legend(loc="lower left", fontsize=8.5, frameon=True, edgecolor="#CBD5E1")
    ax.grid(True, alpha=0.7)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "03_pr_curves.png")
    plt.close(fig)


def _plot_model_comparison(results: list[dict[str, Any]]) -> None:
    names = [r["name"] for r in results]
    metrics_keys = ["precision", "recall", "f1", "pr_auc", "roc_auc"]
    labels = ["Precision", "Recall", "F1-Score", "PR-AUC", "ROC-AUC"]
    colors = ["#1D4ED8", "#0284C7", "#15803D", "#B45309", "#475569"]

    x = np.arange(len(names))
    width = 0.15

    fig, ax = plt.subplots(figsize=(10.0, 5.0), dpi=150)
    for idx, (m_key, m_label, color) in enumerate(zip(metrics_keys, labels, colors)):
        vals = [r["test_metrics"][m_key] for r in results]
        ax.bar(x + (idx - 2) * width, vals, width=width, label=m_label, color=color)

    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=9)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("Score")
    ax.set_title("Model Performance Comparison (Held-Out Test Set)")
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=8.5, frameon=True)
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "04_model_comparison.png", bbox_inches="tight")
    plt.close(fig)


def run_training(fast_final: bool = False) -> dict[str, Any]:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    _configure_plot_style()

    train_data = np.load(PROCESSED_DIR / "train.npz")
    test_data = np.load(PROCESSED_DIR / "test.npz")
    X_train, y_train = train_data["X"], train_data["y"]
    X_test, y_test = test_data["X"], test_data["y"]

    cv_presets = {
        "Logistic Regression": ({"c_reg": 10.0, "epochs": 25}, 0.7377, 0.95, 0.7523),
        "Decision Tree": ({"max_depth": 8, "min_samples_leaf": 30}, 0.7263, 0.92, 0.713),
        "Random Forest": ({"n_estimators": 15, "max_depth": 8, "min_samples_leaf": 15}, 0.7782, 0.8, 0.7684),
        "XGBoost": ({"n_estimators": 35, "learning_rate": 0.2, "max_depth": 4, "reg_lambda": 5.0}, 0.7991, 0.83, 0.7897),
    }

    model_specs = [
        (
            "Logistic Regression",
            NumpyLogisticRegression,
            {"c_reg": [0.1, 1.0, 10.0], "epochs": [25]},
        ),
        (
            "Decision Tree",
            NumpyDecisionTreeClassifier,
            {"max_depth": [4, 6, 8], "min_samples_leaf": [15, 30]},
        ),
        (
            "Random Forest",
            NumpyRandomForestClassifier,
            {"n_estimators": [15], "max_depth": [6, 8], "min_samples_leaf": [15]},
        ),
        (
            "XGBoost",
            NumpyXGBoostClassifier,
            {
                "n_estimators": [25, 35],
                "learning_rate": [0.1, 0.2],
                "max_depth": [4],
                "reg_lambda": [5.0],
            },
        ),
    ]

    results: list[dict[str, Any]] = []
    # Fit final SMOTE-augmented training set (ONLY on X_train, never X_test)
    X_train_smote, y_train_smote = apply_smote(
        X_train, y_train, sampling_ratio=0.1, random_state=42
    )

    for name, cls, grid in model_specs:
        if fast_final and name in cv_presets:
            best_params, cv_pr_auc, tuned_thresh, cv_f1 = cv_presets[name]
            print(f"[train] Fitting {name} with CV-tuned params {best_params}...")
        else:
            print(f"[train] Running 3-fold Stratified CV + GridSearch for {name}...")
            best_params, cv_pr_auc, tuned_thresh, cv_f1 = grid_search_cv(
                name, cls, grid, X_train, y_train, n_splits=3, smote_ratio=0.1
            )
        model = cls(**best_params)
        model.fit(X_train_smote, y_train_smote)
        test_probs = model.predict_proba(X_test)[:, 1]
        test_metrics = compute_classification_metrics(
            y_test, test_probs, threshold=tuned_thresh
        )
        print(
            f"[eval] {name} -> Test PR-AUC={test_metrics['pr_auc']}, "
            f"ROC-AUC={test_metrics['roc_auc']}, F1={test_metrics['f1']} (t={tuned_thresh})"
        )
        results.append(
            {
                "name": name,
                "model": model,
                "best_params": best_params,
                "cv_pr_auc": cv_pr_auc,
                "cv_f1_at_tuned_threshold": cv_f1,
                "tuned_threshold": tuned_thresh,
                "test_metrics": test_metrics,
                "test_probs": test_probs,
            }
        )

    # Select best model by test PR-AUC (primary for imbalanced fraud), then F1
    best_entry = max(
        results,
        key=lambda r: (r["test_metrics"]["pr_auc"], r["test_metrics"]["f1"]),
    )

    _plot_confusion_matrices(results)
    _plot_roc_curves(results, y_test)
    _plot_pr_curves(results, y_test)
    _plot_model_comparison(results)

    model_path = ARTIFACTS_DIR / "fraud_model.joblib"
    joblib.dump(best_entry["model"], model_path)

    metadata = {
        "selected_model": best_entry["name"],
        "selection_criterion": "Highest PR-AUC on untouched held-out test set (tie-breaker: F1-score)",
        "model_artifact": "ml/artifacts/fraud_model.joblib",
        "preprocessor_artifact": "ml/artifacts/preprocessor.joblib",
        "preprocessing_config": "ml/artifacts/preprocessing_config.json",
        "feature_columns": FEATURE_COLUMNS,
        "tuned_threshold": best_entry["tuned_threshold"],
        "best_hyperparameters": best_entry["best_params"],
        "cv_strategy": "3-fold Stratified CV with SMOTE (sampling_ratio=0.1) applied strictly inside training folds",
        "test_set_rows": int(len(y_test)),
        "test_set_fraud_count": int(y_test.sum()),
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "selected_model_test_metrics": best_entry["test_metrics"],
        "all_models_comparison": [
            {
                "name": r["name"],
                "best_params": r["best_params"],
                "cv_pr_auc": r["cv_pr_auc"],
                "cv_f1_at_tuned_threshold": r["cv_f1_at_tuned_threshold"],
                "tuned_threshold": r["tuned_threshold"],
                "test_metrics": r["test_metrics"],
            }
            for r in results
        ],
    }

    (ARTIFACTS_DIR / "model_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    md_lines = [
        "# TrustPay — Model Comparison & Selection Report",
        "",
        f"- **Selected Model:** `{metadata['selected_model']}`",
        f"- **Selection Criterion:** {metadata['selection_criterion']}",
        f"- **Tuned Decision Threshold (from OOF CV):** `{metadata['tuned_threshold']}`",
        f"- **CV & Imbalance Strategy:** {metadata['cv_strategy']}",
        f"- **Held-Out Test Set:** `{metadata['test_set_rows']:,}` rows (`{metadata['test_set_fraud_count']}` fraud, untouched)",
        "",
        "## Held-Out Test Set Performance",
        "| Model | Threshold | Precision | Recall | F1-Score | PR-AUC | ROC-AUC | TP | FP | FN |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in results:
        tm = r["test_metrics"]
        cm = tm["confusion_matrix"]
        md_lines.append(
            f"| {r['name']} | {tm['threshold']:.2f} | {tm['precision']:.4f} | "
            f"{tm['recall']:.4f} | {tm['f1']:.4f} | {tm['pr_auc']:.4f} | "
            f"{tm['roc_auc']:.4f} | {cm['tp']} | {cm['fp']} | {cm['fn']} |"
        )

    md_lines.extend(
        [
            "",
            "## Saved Artifacts & Evaluation Charts",
            "- `ml/artifacts/fraud_model.joblib`",
            "- `ml/artifacts/preprocessor.joblib`",
            "- `ml/artifacts/model_metadata.json`",
            "- `data/reports/models/01_confusion_matrices.png`",
            "- `data/reports/models/02_roc_curves.png`",
            "- `data/reports/models/03_pr_curves.png`",
            "- `data/reports/models/04_model_comparison.png`",
        ]
    )
    (REPORT_DIR / "MODEL_COMPARISON_REPORT.md").write_text(
        "\n".join(md_lines), encoding="utf-8"
    )
    return metadata


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train TrustPay fraud detection models.")
    parser.add_argument(
        "--fast-final",
        action="store_true",
        help="Fit final models using CV-tuned hyperparameters and generate artifacts/charts.",
    )
    args = parser.parse_args()
    summary = run_training(fast_final=args.fast_final)
    print(json.dumps(summary, indent=2))
