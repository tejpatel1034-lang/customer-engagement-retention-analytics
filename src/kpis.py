"""Key Performance Indicators (KPIs) defined in the project brief."""
from __future__ import annotations

import pandas as pd


def churn_rate(s: pd.Series) -> float:
    return float(s.mean()) if len(s) else float("nan")


def engagement_retention_ratio(df: pd.DataFrame) -> dict:
    """Active vs inactive churn comparison."""
    c_a = churn_rate(df[df["IsActiveMember"] == 1]["Exited"])
    c_i = churn_rate(df[df["IsActiveMember"] == 0]["Exited"])
    return {
        "active_churn": c_a, "inactive_churn": c_i,
        "churn_ratio_inactive_to_active": c_i / c_a if c_a else float("nan"),
        "retention_ratio_active_to_inactive": (1 - c_a) / (1 - c_i) if c_i < 1 else float("nan"),
    }


def product_depth_index(df: pd.DataFrame) -> pd.DataFrame:
    """Retention by product count, indexed to overall retention (1.00 = portfolio average)."""
    overall_ret = 1 - df["Exited"].mean()
    t = df.groupby("NumOfProducts").agg(Customers=("Exited", "size"), Churned=("Exited", "sum"))
    t["ChurnRate"] = t["Churned"] / t["Customers"]
    t["RetentionRate"] = 1 - t["ChurnRate"]
    t["ProductDepthIndex"] = t["RetentionRate"] / overall_ret
    return t.reset_index()


def high_balance_disengagement_rate(df: pd.DataFrame) -> dict:
    """Premium churn risk: share of high-balance customers who are inactive, and how many churn."""
    hb = df[df["HighBalance"] == 1]
    ihb = hb[hb["IsActiveMember"] == 0]
    return {
        "high_balance_customers": len(hb),
        "inactive_high_balance": len(ihb),
        "disengagement_rate": len(ihb) / len(hb) if len(hb) else float("nan"),
        "churn_rate_inactive_high_balance": churn_rate(ihb["Exited"]),
        "churn_rate_active_high_balance": churn_rate(hb[hb["IsActiveMember"] == 1]["Exited"]),
        "churn_rate_high_balance": churn_rate(hb["Exited"]),
        "balance_lost_inactive_high_balance": float(ihb[ihb["Exited"] == 1]["Balance"].sum()),
    }


def credit_card_stickiness(df: pd.DataFrame) -> dict:
    """Card ownership retention impact (>1 means card holders are stickier)."""
    card, nocard = churn_rate(df[df["HasCrCard"] == 1]["Exited"]), churn_rate(df[df["HasCrCard"] == 0]["Exited"])
    return {"card_churn": card, "no_card_churn": nocard, "stickiness_score": (1 - card) / (1 - nocard)}


def relationship_strength_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Churn rate per Relationship Strength band (validates the composite score)."""
    t = df.groupby("RSIBand", observed=True).agg(
        Customers=("Exited", "size"), AvgRSI=("RelationshipStrength", "mean"), ChurnRate=("Exited", "mean"))
    return t.reset_index()


def kpi_snapshot(df: pd.DataFrame) -> dict:
    return {
        "Engagement Retention Ratio": engagement_retention_ratio(df),
        "High-Balance Disengagement Rate": high_balance_disengagement_rate(df),
        "Credit Card Stickiness Score": credit_card_stickiness(df),
    }
