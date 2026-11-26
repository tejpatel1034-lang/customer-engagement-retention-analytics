"""Steps 2 & 5 - Engagement classification, relationship scoring, retention thresholds."""
from __future__ import annotations

import numpy as np
import pandas as pd

PROFILE_ORDER = ["Active Engaged", "Active Low-Product", "Inactive Disengaged", "Inactive High-Balance"]
PROFILE_DEFINITIONS = {
    "Active Engaged": "Active member holding 2+ products",
    "Active Low-Product": "Active member holding only 1 product",
    "Inactive Disengaged": "Inactive member, balance below the high-balance threshold",
    "Inactive High-Balance": "Inactive member whose balance is at/above the high-balance threshold",
}
DEFAULT_HIGH_BALANCE_QUANTILE = 0.75
DEFAULT_HIGH_SALARY_QUANTILE = 0.75


def high_balance_threshold(df: pd.DataFrame, quantile: float = DEFAULT_HIGH_BALANCE_QUANTILE) -> float:
    """Balance level treated as 'premium' (default: top quartile of all customers)."""
    return float(df["Balance"].quantile(quantile))


def classify_engagement(df: pd.DataFrame, balance_threshold: float | None = None) -> pd.Series:
    """Mutually-exclusive engagement profile for every customer."""
    thr = high_balance_threshold(df) if balance_threshold is None else balance_threshold
    active = df["IsActiveMember"] == 1
    conditions = [
        active & (df["NumOfProducts"] >= 2),
        active & (df["NumOfProducts"] == 1),
        ~active & (df["Balance"] >= thr),
        ~active & (df["Balance"] < thr),
    ]
    labels = ["Active Engaged", "Active Low-Product", "Inactive High-Balance", "Inactive Disengaged"]
    return pd.Series(np.select(conditions, labels, default="Unclassified"), index=df.index, name="EngagementProfile")


def product_retention_scores(df: pd.DataFrame) -> dict:
    """Data-driven product-depth score: observed retention rate of each product-count group (0-1)."""
    return df.groupby("NumOfProducts")["Exited"].apply(lambda s: 1 - s.mean()).to_dict()


def relationship_strength_score(df: pd.DataFrame, weights: dict | None = None) -> pd.Series:
    """Relationship Strength Index (0-100) combining engagement and product utilisation.

    Components (default weights sum to 100):
        activity 40 - IsActiveMember
        products 30 - observed retention of the customer's product-count group (min-max scaled)
        card     10 - HasCrCard
        tenure   20 - Tenure / 10
    """
    w = {"activity": 40, "products": 30, "card": 10, "tenure": 20}
    if weights:
        w.update(weights)
    total = sum(w.values())
    prod_map = product_retention_scores(df)
    prod_score = df["NumOfProducts"].map(prod_map)
    prod_score = (prod_score - prod_score.min()) / (prod_score.max() - prod_score.min() + 1e-9)
    score = (w["activity"] * df["IsActiveMember"] + w["products"] * prod_score
             + w["card"] * df["HasCrCard"] + w["tenure"] * (df["Tenure"] / 10))
    return (score / total * 100).rename("RelationshipStrength")


def rsi_band(score: pd.Series) -> pd.Series:
    bins = [-0.01, 25, 50, 75, 100.01]
    labels = ["Weak (0-25)", "Moderate (25-50)", "Strong (50-75)", "Very Strong (75-100)"]
    return pd.cut(score, bins=bins, labels=labels).rename("RSIBand")


def enrich(df: pd.DataFrame, balance_threshold: float | None = None, salary_threshold: float | None = None,
           balance_quantile: float = DEFAULT_HIGH_BALANCE_QUANTILE,
           salary_quantile: float = DEFAULT_HIGH_SALARY_QUANTILE) -> pd.DataFrame:
    """Return a copy of df with all derived analytical columns.

    Thresholds can be given as absolute values (used by the dashboard sliders) or derived from quantiles.
    """
    out = df.copy()
    thr = balance_threshold if balance_threshold is not None else high_balance_threshold(out, balance_quantile)
    out["HighBalance"] = (out["Balance"] >= thr).astype(int)
    out["EngagementProfile"] = classify_engagement(out, thr)
    out["ProductSegment"] = np.where(out["NumOfProducts"] == 1, "Single-product", "Multi-product")
    out["BalanceSalaryRatio"] = out["Balance"] / out["EstimatedSalary"]
    sal_thr = salary_threshold if salary_threshold is not None else out["EstimatedSalary"].quantile(salary_quantile)
    out["HighSalary"] = (out["EstimatedSalary"] >= sal_thr).astype(int)
    out["SalaryBalanceFlag"] = np.select(
        [(out["Balance"] == 0) & (out["HighSalary"] == 1),
         (out["Balance"] >= thr) & (out["EstimatedSalary"] < out["EstimatedSalary"].median())],
        ["High salary, zero balance", "High balance, below-median salary"], default="Aligned")
    out["RelationshipStrength"] = relationship_strength_score(out)
    out["RSIBand"] = rsi_band(out["RelationshipStrength"])
    out["StickyCustomer"] = ((out["IsActiveMember"] == 1) & (out["NumOfProducts"] == 2) & (out["Tenure"] >= 3)).astype(int)
    out["AtRiskPremium"] = ((out["HighBalance"] == 1) & (out["IsActiveMember"] == 0)).astype(int)
    return out
