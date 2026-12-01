"""Exploratory Data Analysis (EDA) for the ULB Credit Card Fraud dataset.

Generates summary statistics, correlation analysis, a Markdown EDA report,
and static institutional-style PNG charts under data/reports/eda/.
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = REPO_ROOT / "data" / "raw" / "creditcard.csv"
EDA_DIR = REPO_ROOT / "data" / "reports" / "eda"
MPL_CACHE = REPO_ROOT / "data" / ".mplconfig"
MPL_CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CACHE))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FEATURE_COLUMNS = ["Time", *[f"V{i}" for i in range(1, 29)], "Amount"]
ALL_COLUMNS = [*FEATURE_COLUMNS, "Class"]


def load_dataset_numpy(csv_path: Path = RAW_CSV) -> tuple[np.ndarray, np.ndarray, int, dict[str, int]]:
    """Load creditcard.csv into (X, y) float64/int64 arrays and count missing/duplicates."""
    rows: list[list[float]] = []
    labels: list[int] = []
    missing_by_col: dict[str, int] = {col: 0 for col in ALL_COLUMNS}
    seen: set[tuple[str, ...]] = set()
    duplicate_count = 0

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if header != ALL_COLUMNS:
            raise ValueError(f"Unexpected header: {header}")

        for raw_row in reader:
            row_key = tuple(raw_row)
            if row_key in seen:
                duplicate_count += 1
            else:
                seen.add(row_key)

            for idx, val in enumerate(raw_row):
                if val == "" or val.lower() in {"na", "nan", "null"}:
                    missing_by_col[ALL_COLUMNS[idx]] += 1

            rows.append([float(v) for v in raw_row[:-1]])
            labels.append(int(float(raw_row[-1])))

    X = np.asarray(rows, dtype=np.float64)
    y = np.asarray(labels, dtype=np.int64)
    return X, y, duplicate_count, missing_by_col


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
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.labelsize": 9,
        }
    )


def run_eda() -> dict:
    EDA_DIR.mkdir(parents=True, exist_ok=True)
    _configure_plot_style()

    X, y, duplicate_count, missing_by_col = load_dataset_numpy()
    n_rows, n_features = X.shape
    total_cols = n_features + 1

    fraud_mask = y == 1
    genuine_mask = y == 0
    n_fraud = int(fraud_mask.sum())
    n_genuine = int(genuine_mask.sum())
    fraud_pct = round((n_fraud / n_rows) * 100, 4)
    genuine_pct = round((n_genuine / n_rows) * 100, 4)

    # Amount & Time stats
    amount = X[:, FEATURE_COLUMNS.index("Amount")]
    time_sec = X[:, FEATURE_COLUMNS.index("Time")]

    def _stats(arr: np.ndarray) -> dict[str, float]:
        return {
            "min": round(float(np.min(arr)), 4),
            "p25": round(float(np.percentile(arr, 25)), 4),
            "median": round(float(np.median(arr)), 4),
            "mean": round(float(np.mean(arr)), 4),
            "p75": round(float(np.percentile(arr, 75)), 4),
            "p95": round(float(np.percentile(arr, 95)), 4),
            "p99": round(float(np.percentile(arr, 99)), 4),
            "max": round(float(np.max(arr)), 4),
            "std": round(float(np.std(arr)), 4),
        }

    # Pearson correlation with Class
    y_float = y.astype(np.float64)
    y_centered = y_float - y_float.mean()
    y_norm = np.sqrt(np.sum(y_centered ** 2))

    correlations: dict[str, float] = {}
    for idx, col in enumerate(FEATURE_COLUMNS):
        col_vals = X[:, idx]
        col_centered = col_vals - col_vals.mean()
        denom = np.sqrt(np.sum(col_centered ** 2)) * y_norm
        corr = float(np.sum(col_centered * y_centered) / denom) if denom > 0 else 0.0
        correlations[col] = round(corr, 4)

    top_features = sorted(
        correlations.items(), key=lambda kv: abs(kv[1]), reverse=True
    )

    # Chart 1: Class Distribution
    fig, ax = plt.subplots(figsize=(6.5, 4.0), dpi=150)
    bars = ax.bar(
        ["Genuine (0)", "Fraud (1)"],
        [n_genuine, n_fraud],
        color=["#15803D", "#B91C1C"],
        edgecolor="#0F172A",
        linewidth=0.6,
        width=0.5,
    )
    ax.set_yscale("log")
    ax.set_ylabel("Transaction Count (Log Scale)")
    ax.set_title("Target Class Distribution (ULB Credit Card Dataset)")
    ax.grid(axis="y", alpha=0.8)
    ax.set_axisbelow(True)
    for bar, count, pct in zip(bars, [n_genuine, n_fraud], [genuine_pct, fraud_pct]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            count * 1.15,
            f"{count:,}\n({pct:.4f}%)",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
        )
    ax.set_ylim(1, n_genuine * 3.5)
    fig.tight_layout()
    fig.savefig(EDA_DIR / "01_class_distribution.png")
    plt.close(fig)

    # Chart 2: Amount Distribution (Fraud vs Genuine)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.0, 4.0), dpi=150)
    bins = np.linspace(0, np.log1p(amount.max()), 40)
    ax1.hist(
        np.log1p(amount[genuine_mask]),
        bins=bins,
        density=True,
        alpha=0.55,
        color="#1D4ED8",
        label="Genuine (0)",
        edgecolor="#1E40AF",
        linewidth=0.4,
    )
    ax1.hist(
        np.log1p(amount[fraud_mask]),
        bins=bins,
        density=True,
        alpha=0.65,
        color="#B91C1C",
        label="Fraud (1)",
        edgecolor="#7F1D1D",
        linewidth=0.4,
    )
    ax1.set_title("Log1p(Amount) Density: Fraud vs Genuine")
    ax1.set_xlabel("log(1 + Amount)")
    ax1.set_ylabel("Density")
    ax1.legend(frameon=True, edgecolor="#CBD5E1")
    ax1.grid(True, alpha=0.7)

    bp = ax2.boxplot(
        [amount[genuine_mask], amount[fraud_mask]],
        tick_labels=["Genuine (0)", "Fraud (1)"],
        showfliers=False,
        patch_artist=True,
    )
    for patch, color in zip(bp["boxes"], ["#DBEAFE", "#FEE2E2"]):
        patch.set_facecolor(color)
        patch.set_edgecolor("#475569")
    ax2.set_title("Transaction Amount (Outliers Hidden)")
    ax2.set_ylabel("Amount ($)")
    ax2.grid(axis="y", alpha=0.7)
    fig.tight_layout()
    fig.savefig(EDA_DIR / "02_amount_distribution.png")
    plt.close(fig)

    # Chart 3: Time Distribution (Hourly Volume & Fraud Rate)
    hours = np.floor(time_sec / 3600.0).astype(int)
    max_hour = int(hours.max())
    hour_range = np.arange(0, max_hour + 1)
    hourly_total = np.bincount(hours, minlength=max_hour + 1)
    hourly_fraud = np.bincount(hours[fraud_mask], minlength=max_hour + 1)
    hourly_rate = np.where(hourly_total > 0, (hourly_fraud / hourly_total) * 100.0, 0.0)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9.5, 5.5), dpi=150, sharex=True)
    ax1.plot(hour_range, hourly_total, color="#1D4ED8", linewidth=1.4)
    ax1.set_ylabel("Transactions / Hour")
    ax1.set_title("Transaction Volume & Fraud Rate Across 48-Hour Window")
    ax1.grid(True, alpha=0.7)

    ax2.bar(hour_range, hourly_rate, color="#B91C1C", edgecolor="#7F1D1D", linewidth=0.4)
    ax2.set_xlabel("Elapsed Time (Hours)")
    ax2.set_ylabel("Fraud Rate (%)")
    ax2.grid(True, alpha=0.7)
    fig.tight_layout()
    fig.savefig(EDA_DIR / "03_time_distribution.png")
    plt.close(fig)

    # Chart 4: Top 6 Correlated Features (Fraud vs Genuine)
    top6_names = [name for name, _ in top_features[:6]]
    fig, axes = plt.subplots(2, 3, figsize=(11.0, 6.2), dpi=150)
    for ax, feat in zip(axes.ravel(), top6_names):
        col_idx = FEATURE_COLUMNS.index(feat)
        g_vals = X[genuine_mask, col_idx]
        f_vals = X[fraud_mask, col_idx]
        lo = float(np.percentile(np.concatenate([g_vals, f_vals]), 1))
        hi = float(np.percentile(np.concatenate([g_vals, f_vals]), 99))
        f_bins = np.linspace(lo, hi, 32)
        ax.hist(g_vals, bins=f_bins, density=True, alpha=0.5, color="#1D4ED8", label="Genuine")
        ax.hist(f_vals, bins=f_bins, density=True, alpha=0.6, color="#B91C1C", label="Fraud")
        ax.set_title(f"{feat} (r = {correlations[feat]:+.3f})")
        ax.grid(True, alpha=0.6)
    axes[0, 0].legend(fontsize=8, frameon=True, edgecolor="#CBD5E1")
    fig.suptitle("Top 6 Features by |Correlation| with Fraud Class", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(EDA_DIR / "04_top_features_comparison.png")
    plt.close(fig)

    # Chart 5: Correlation Heatmap (Top 10 features + Amount + Time + Class)
    heat_cols = [name for name, _ in top_features[:10]]
    for extra in ("Amount", "Time"):
        if extra not in heat_cols:
            heat_cols.append(extra)
    heat_cols.append("Class")

    heat_arrays = [
        X[:, FEATURE_COLUMNS.index(c)] if c != "Class" else y_float for c in heat_cols
    ]
    corr_matrix = np.corrcoef(np.vstack(heat_arrays))

    fig, ax = plt.subplots(figsize=(9.0, 7.5), dpi=150)
    im = ax.imshow(corr_matrix, cmap="RdBu_r", vmin=-1.0, vmax=1.0)
    ax.set_xticks(range(len(heat_cols)))
    ax.set_yticks(range(len(heat_cols)))
    ax.set_xticklabels(heat_cols, rotation=45, ha="right", fontsize=8)
    ax.set_yticklabels(heat_cols, fontsize=8)
    ax.set_title("Correlation Heatmap (Top Predictive Features, Amount, Time, Class)")
    for i in range(len(heat_cols)):
        for j in range(len(heat_cols)):
            val = corr_matrix[i, j]
            ax.text(
                j,
                i,
                f"{val:.2f}",
                ha="center",
                va="center",
                fontsize=6.5,
                color="#FFFFFF" if abs(val) > 0.5 else "#0F172A",
            )
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(EDA_DIR / "05_correlation_heatmap.png")
    plt.close(fig)

    summary = {
        "rows": n_rows,
        "columns": total_cols,
        "dtypes": {col: ("int64" if col == "Class" else "float64") for col in ALL_COLUMNS},
        "missing_values_total": int(sum(missing_by_col.values())),
        "duplicate_rows": duplicate_count,
        "class_distribution": {
            "genuine_count": n_genuine,
            "genuine_percent": genuine_pct,
            "fraud_count": n_fraud,
            "fraud_percent": fraud_pct,
        },
        "amount_stats_all": _stats(amount),
        "amount_stats_genuine": _stats(amount[genuine_mask]),
        "amount_stats_fraud": _stats(amount[fraud_mask]),
        "time_stats_seconds": _stats(time_sec),
        "top_10_correlated_features": [
            {"feature": name, "pearson_r_with_class": r}
            for name, r in top_features[:10]
        ],
        "charts": [
            "data/reports/eda/01_class_distribution.png",
            "data/reports/eda/02_amount_distribution.png",
            "data/reports/eda/03_time_distribution.png",
            "data/reports/eda/04_top_features_comparison.png",
            "data/reports/eda/05_correlation_heatmap.png",
        ],
    }

    (EDA_DIR / "eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md = [
        "# TrustPay — Exploratory Data Analysis (EDA) Report",
        "",
        "## 1. Dataset Overview",
        f"- **Rows:** {n_rows:,}",
        f"- **Columns:** {total_cols} (`Time`, `V1`–`V28`, `Amount`, `Class`)",
        "- **Data Types:** `float64` for `Time`, `V1`–`V28`, `Amount`; `int64` for `Class`",
        f"- **Missing Values:** {summary['missing_values_total']}",
        f"- **Exact Duplicate Rows:** {duplicate_count:,}",
        "",
        "## 2. Target Class Distribution",
        f"- **Genuine (`Class = 0`):** {n_genuine:,} ({genuine_pct}%)",
        f"- **Fraud (`Class = 1`):** {n_fraud:,} ({fraud_pct}%)",
        "",
        "## 3. Amount Distribution",
        f"- **All Transactions:** median `{summary['amount_stats_all']['median']}`, mean `{summary['amount_stats_all']['mean']}`, max `{summary['amount_stats_all']['max']}`",
        f"- **Genuine (`0`):** median `{summary['amount_stats_genuine']['median']}`, mean `{summary['amount_stats_genuine']['mean']}`, p95 `{summary['amount_stats_genuine']['p95']}`",
        f"- **Fraud (`1`):** median `{summary['amount_stats_fraud']['median']}`, mean `{summary['amount_stats_fraud']['mean']}`, p95 `{summary['amount_stats_fraud']['p95']}`",
        "",
        "## 4. Top 10 Features by |Correlation| with Fraud (`Class`)",
        "| Rank | Feature | Pearson r |",
        "| :--- | :--- | ---: |",
    ]
    for rank, item in enumerate(summary["top_10_correlated_features"], start=1):
        md.append(f"| {rank} | `{item['feature']}` | `{item['pearson_r_with_class']:+.4f}` |")

    md.extend(
        [
            "",
            "## 5. Generated Visualizations",
            "- `data/reports/eda/01_class_distribution.png`",
            "- `data/reports/eda/02_amount_distribution.png`",
            "- `data/reports/eda/03_time_distribution.png`",
            "- `data/reports/eda/04_top_features_comparison.png`",
            "- `data/reports/eda/05_correlation_heatmap.png`",
        ]
    )
    (EDA_DIR / "EDA_REPORT.md").write_text("\n".join(md), encoding="utf-8")
    return summary


if __name__ == "__main__":
    result = run_eda()
    print(json.dumps(result, indent=2))
