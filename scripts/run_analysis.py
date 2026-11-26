"""Run the full analytical pipeline: validation -> profiles -> KPIs -> tests -> figures + tables.

Usage:  python scripts/run_analysis.py
Outputs: reports/figures/*.png, reports/tables/*.csv, reports/results.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src import analysis as an
from src import kpis
from src.data_loader import load_validated
from src.engagement import PROFILE_ORDER, enrich, high_balance_threshold

FIG = ROOT / "reports" / "figures"
TAB = ROOT / "reports" / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

NAVY, TEAL, ORANGE, RED, GREY = "#1F3A5F", "#2A9D8F", "#E9A03B", "#C8443B", "#8A94A6"
PROFILE_COLORS = {"Active Engaged": TEAL, "Active Low-Product": "#7FB7BE",
                  "Inactive Disengaged": ORANGE, "Inactive High-Balance": RED}
sns.set_theme(style="whitegrid", font="DejaVu Sans")
plt.rcParams.update({"figure.dpi": 130, "axes.titleweight": "bold", "axes.titlesize": 12, "axes.spines.top": False,
                     "axes.spines.right": False})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)


def pct_labels(ax, fmt="{:.1%}"):
    for c in ax.containers:
        ax.bar_label(c, labels=[fmt.format(v) for v in c.datavalues], padding=2, fontsize=9)


def main() -> dict:
    df, report = load_validated()
    d = enrich(df)
    overall = d["Exited"].mean()
    thr = high_balance_threshold(df)

    # ---------- tables ----------
    evc = an.engagement_vs_churn(d).set_index("EngagementProfile").loc[PROFILE_ORDER].reset_index()
    pdi = kpis.product_depth_index(d)
    svm = an.single_vs_multi(d)
    pmix = an.product_mix_churn(d)
    bam = an.balance_activity_matrix(d)
    sbm = an.salary_balance_mismatch(d)
    sticky = an.sticky_profile(d)
    rsi = kpis.relationship_strength_summary(d)
    tiers = an.churn_stability_across_tiers(d)
    thresholds = an.engagement_thresholds(d)
    sig = an.significance_table(d)
    model, logit = an.logistic_driver_model(d)
    auc = an.cv_auc(d)
    at_risk = an.at_risk_premium(d)
    snap = kpis.kpi_snapshot(d)

    for name, t in {"engagement_profiles": evc, "product_depth_index": pdi, "single_vs_multi": svm,
                    "product_activity_mix": pmix, "balance_activity_matrix": bam.reset_index(),
                    "salary_balance_mismatch": sbm, "sticky_customers": sticky, "rsi_bands": rsi,
                    "rsi_by_geography": tiers.reset_index(), "engagement_thresholds": thresholds,
                    "statistical_significance": sig, "logistic_regression": logit,
                    "validation_report": report.to_frame(), "at_risk_premium_customers": at_risk}.items():
        t.to_csv(TAB / f"{name}.csv", index=False)

    # ---------- figures ----------
    # 1 engagement vs churn
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.bar(evc["EngagementProfile"], evc["ChurnRate"], color=[PROFILE_COLORS[p] for p in evc["EngagementProfile"]])
    ax.axhline(overall, ls="--", color=GREY); ax.text(3.45, overall + .005, f"Portfolio {overall:.1%}", ha="right", color=GREY, fontsize=9)
    ax.set_ylabel("Churn rate"); ax.set_title("Churn rate by engagement profile")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    for i, (r, n) in enumerate(zip(evc["ChurnRate"], evc["Customers"])):
        ax.text(i, r + .006, f"{r:.1%}\n(n={n:,})", ha="center", fontsize=9)
    ax.set_ylim(0, .38); plt.setp(ax.get_xticklabels(), rotation=12)
    save(fig, "01_engagement_profile_churn.png")

    # 2 products
    fig, ax = plt.subplots(figsize=(7, 4.2))
    cols = [TEAL if r < overall else RED for r in pdi["ChurnRate"]]
    ax.bar(pdi["NumOfProducts"].astype(str), pdi["ChurnRate"], color=cols)
    for i, (r, n) in enumerate(zip(pdi["ChurnRate"], pdi["Customers"])):
        ax.text(i, r + .015, f"{r:.1%}\n(n={n:,})", ha="center", fontsize=9)
    ax.axhline(overall, ls="--", color=GREY); ax.set_ylim(0, 1.18)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_xlabel("Number of products"); ax.set_ylabel("Churn rate"); ax.set_title("Churn rate by number of products")
    save(fig, "02_products_churn.png")

    # 3 product x activity
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    piv = pmix.pivot(index="NumOfProducts", columns="Status", values="ChurnRate")[["Active", "Inactive"]]
    piv.plot.bar(ax=ax, color=[TEAL, ORANGE], width=.75, rot=0)
    pct_labels(ax, "{:.0%}"); ax.set_ylim(0, 1.15); ax.set_ylabel("Churn rate"); ax.set_xlabel("Number of products")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_title("Product depth x activity status"); ax.legend(title="")
    save(fig, "03_product_activity_mix.png")

    # 4 balance x activity heat
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    sns.heatmap(bam[["Active", "Inactive"]], annot=True, fmt=".1%", cmap="YlOrRd", vmin=0, vmax=.55, ax=ax,
                cbar_kws={"label": "Churn rate"})
    ax.set_title("Churn: balance band x activity"); ax.set_ylabel("Balance band"); ax.set_xlabel("")
    save(fig, "04_balance_activity_heatmap.png")

    # 5 RSI bands
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    axes[0].bar(rsi["RSIBand"].astype(str), rsi["ChurnRate"], color=[RED, ORANGE, "#7FB7BE", TEAL])
    for i, (r, n) in enumerate(zip(rsi["ChurnRate"], rsi["Customers"])):
        axes[0].text(i, r + .012, f"{r:.1%}\n(n={n:,})", ha="center", fontsize=9)
    axes[0].set_ylim(0, .9); axes[0].set_title("Churn by Relationship Strength band")
    axes[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}")); plt.setp(axes[0].get_xticklabels(), rotation=12)
    sns.heatmap(tiers, annot=True, fmt=".1%", cmap="YlOrRd", ax=axes[1], cbar=False)
    axes[1].set_title("Churn stability: RSI band x country"); axes[1].set_ylabel(""); axes[1].set_xlabel("")
    save(fig, "05_relationship_strength.png")

    # 6 thresholds
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.plot(thresholds["Threshold"], thresholds["ChurnBelow"], marker="o", color=RED, label="Below threshold")
    ax.plot(thresholds["Threshold"], thresholds["ChurnAbove"], marker="o", color=TEAL, label="At/above threshold")
    ax.axhline(overall, ls="--", color=GREY)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_xlabel("Relationship Strength Index threshold"); ax.set_ylabel("Churn rate")
    ax.set_title("Engagement threshold scan"); ax.legend()
    save(fig, "06_threshold_scan.png")

    # 7 high-value disengaged scatter
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    samp = d.sample(3000, random_state=1)
    for p in PROFILE_ORDER:
        s = samp[samp["EngagementProfile"] == p]
        ax.scatter(s["EstimatedSalary"] / 1e3, s["Balance"] / 1e3, s=9, alpha=.55, color=PROFILE_COLORS[p], label=p)
    ax.axhline(thr / 1e3, ls="--", color=NAVY); ax.text(2, thr / 1e3 + 3, f"High-balance threshold ≈ €{thr/1e3:,.0f}k", fontsize=9, color=NAVY)
    ax.set_xlabel("Estimated salary (€k)"); ax.set_ylabel("Balance (€k)"); ax.set_title("Salary vs balance by engagement profile (3,000-customer sample)")
    ax.legend(markerscale=2.5, fontsize=8, loc="lower right")
    save(fig, "07_salary_balance_scatter.png")

    # 8 effect sizes
    fig, ax = plt.subplots(figsize=(7.5, 5))
    s2 = sig.sort_values("EffectSize")
    ax.barh(s2["Variable"], s2["EffectSize"], color=[TEAL if sg else GREY for sg in s2["Significant"]])
    ax.set_xlabel("Effect size (Cramér's V / |rank-biserial r|)"); ax.set_title("Association with churn (teal = significant, p<0.05)")
    save(fig, "08_effect_sizes.png")

    # 9 odds ratios
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    ci = np.exp(model.conf_int().drop(index="const"))
    lg = logit.set_index("Feature")
    order = lg["OddsRatio"].sort_values().index
    for i, f in enumerate(order):
        ax.plot([ci.loc[f, 0], ci.loc[f, 1]], [i, i], color=GREY)
        ax.scatter(lg.loc[f, "OddsRatio"], i, color=RED if lg.loc[f, "OddsRatio"] > 1 else TEAL, zorder=3)
    ax.axvline(1, ls="--", color=NAVY); ax.set_xscale("log"); ax.set_yticks(range(len(order))); ax.set_yticklabels(order)
    ax.set_xlabel("Odds ratio (log scale, 95% CI)"); ax.set_title("Logistic regression: churn drivers")
    save(fig, "09_odds_ratios.png")

    # 10 AUC
    fig, ax = plt.subplots(figsize=(7, 3.8))
    names = list(auc); vals = [auc[k][0] for k in names]; errs = [auc[k][1] for k in names]
    ax.bar(names, vals, yerr=errs, color=[TEAL, ORANGE, NAVY], capsize=4)
    for i, v in enumerate(vals): ax.text(i, v + .02, f"{v:.3f}", ha="center")
    ax.set_ylim(.5, 1); ax.set_ylabel("5-fold CV ROC-AUC"); ax.set_title("Predictive value: behaviour vs demographics")
    plt.setp(ax.get_xticklabels(), fontsize=8)
    save(fig, "10_auc_comparison.png")

    # ---------- results json ----------
    res = {
        "rows": int(len(df)), "overall_churn": float(overall), "high_balance_threshold": float(thr),
        "validation_all_passed": bool(report.all_passed), "kpis": snap,
        "profiles": evc.to_dict("records"), "product_depth": pdi.to_dict("records"),
        "single_vs_multi": svm.to_dict("records"), "sticky": sticky.to_dict("records"),
        "rsi": rsi.assign(RSIBand=rsi["RSIBand"].astype(str)).to_dict("records"),
        "salary_balance": sbm.to_dict("records"), "auc": auc, "at_risk_count": int(len(at_risk)),
        "at_risk_balance": float(at_risk["Balance"].sum()),
        "logit": logit.to_dict("records"), "significance": sig.to_dict("records"),
        "product_activity": pmix.to_dict("records"), "balance_activity": bam.reset_index().astype({"BalanceBand": str}).to_dict("records"),
    }
    (ROOT / "reports" / "results.json").write_text(json.dumps(res, indent=2, default=float))
    print(f"Done. {len(list(FIG.glob('*.png')))} figures, {len(list(TAB.glob('*.csv')))} tables written.")
    return res


if __name__ == "__main__":
    main()
