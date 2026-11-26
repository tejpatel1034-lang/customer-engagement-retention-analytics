"""Steps 3-5 - Product utilisation, financial commitment and retention strength analysis."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def churn_by(df: pd.DataFrame, col: str) -> pd.DataFrame:
    t = df.groupby(col, observed=True).agg(Customers=("Exited", "size"), Churned=("Exited", "sum"))
    t["ChurnRate"] = t["Churned"] / t["Customers"]
    return t.reset_index()


def engagement_vs_churn(df: pd.DataFrame) -> pd.DataFrame:
    t = churn_by(df, "EngagementProfile")
    t["ShareOfCustomers"] = t["Customers"] / t["Customers"].sum()
    t["ShareOfChurners"] = t["Churned"] / t["Churned"].sum()
    return t


def single_vs_multi(df: pd.DataFrame) -> pd.DataFrame:
    return churn_by(df, "ProductSegment")


def product_mix_churn(df: pd.DataFrame) -> pd.DataFrame:
    """Churn by product count x activity status."""
    t = df.groupby(["NumOfProducts", "IsActiveMember"]).agg(
        Customers=("Exited", "size"), ChurnRate=("Exited", "mean")).reset_index()
    t["Status"] = t["IsActiveMember"].map({1: "Active", 0: "Inactive"})
    return t


def balance_activity_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Balance band x activity churn cross-analysis."""
    d = df.copy()
    d["BalanceBand"] = pd.cut(d["Balance"], bins=[-1, 0, 50_000, 100_000, 150_000, np.inf],
                              labels=["Zero", "0-50k", "50-100k", "100-150k", "150k+"])
    d["Status"] = d["IsActiveMember"].map({1: "Active", 0: "Inactive"})
    return d.pivot_table(index="BalanceBand", columns="Status", values="Exited", aggfunc="mean", observed=True)


def salary_balance_mismatch(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("SalaryBalanceFlag")
    t = g.agg(Customers=("Exited", "size"), Churned=("Exited", "sum"), AvgBalance=("Balance", "mean"),
              AvgSalary=("EstimatedSalary", "mean")).reset_index()
    t["ChurnRate"] = t["Churned"] / t["Customers"]
    return t


def at_risk_premium(df: pd.DataFrame) -> pd.DataFrame:
    """High-balance, inactive customers who have NOT yet churned -> retention targets."""
    cols = ["CustomerId", "Surname", "Geography", "Age", "Tenure", "Balance", "NumOfProducts",
            "EstimatedSalary", "RelationshipStrength"]
    out = df[(df["AtRiskPremium"] == 1) & (df["Exited"] == 0)][cols]
    return out.sort_values("Balance", ascending=False).reset_index(drop=True)


def sticky_profile(df: pd.DataFrame) -> pd.DataFrame:
    t = churn_by(df, "StickyCustomer")
    t["Segment"] = t["StickyCustomer"].map({1: "Sticky (active, 2 products, tenure>=3)", 0: "All others"})
    return t


def churn_stability_across_tiers(df: pd.DataFrame) -> pd.DataFrame:
    """Churn stability across engagement tiers: churn by RSI band, split by geography."""
    return df.pivot_table(index="RSIBand", columns="Geography", values="Exited", aggfunc="mean", observed=True)


def engagement_thresholds(df: pd.DataFrame) -> pd.DataFrame:
    """Scan RSI cut-offs; report churn above vs. below each threshold."""
    rows = []
    for thr in range(10, 100, 5):
        above, below = df[df["RelationshipStrength"] >= thr], df[df["RelationshipStrength"] < thr]
        if len(above) < 100 or len(below) < 100:
            continue
        rows.append({"Threshold": thr, "ChurnAbove": above["Exited"].mean(), "ChurnBelow": below["Exited"].mean(),
                     "ShareAbove": len(above) / len(df)})
    t = pd.DataFrame(rows)
    t["Gap"] = t["ChurnBelow"] - t["ChurnAbove"]
    return t


def cramers_v(x: pd.Series, y: pd.Series):
    ct = pd.crosstab(x, y)
    chi2, p, _, _ = stats.chi2_contingency(ct)
    v = np.sqrt(chi2 / (ct.values.sum() * (min(ct.shape) - 1)))
    return float(v), float(p)


def significance_table(df: pd.DataFrame) -> pd.DataFrame:
    """Effect size + p-value for every driver (Cramer's V for categorical, rank-biserial for numeric)."""
    rows = []
    for col in ["IsActiveMember", "NumOfProducts", "HasCrCard", "EngagementProfile", "Geography", "Gender", "RSIBand"]:
        v, p = cramers_v(df[col], df["Exited"])
        rows.append({"Variable": col, "Test": "Chi-square", "EffectSize": v, "p_value": p})
    for col in ["Balance", "EstimatedSalary", "Age", "Tenure", "CreditScore", "RelationshipStrength"]:
        a, b = df[df["Exited"] == 1][col], df[df["Exited"] == 0][col]
        u, p = stats.mannwhitneyu(a, b)
        rows.append({"Variable": col, "Test": "Mann-Whitney U", "EffectSize": abs(1 - 2 * u / (len(a) * len(b))),
                     "p_value": float(p)})
    t = pd.DataFrame(rows)
    t["Significant"] = t["p_value"] < 0.05
    return t.sort_values("EffectSize", ascending=False).reset_index(drop=True)


def logistic_driver_model(df: pd.DataFrame):
    """Multivariate check: do engagement & product depth still matter after controlling for demographics?"""
    import statsmodels.api as sm
    X = pd.DataFrame({
        "IsActiveMember": df["IsActiveMember"],
        "Products_2": (df["NumOfProducts"] == 2).astype(int),
        "Products_3plus": (df["NumOfProducts"] >= 3).astype(int),
        "HasCrCard": df["HasCrCard"], "HighBalance": df["HighBalance"], "Tenure": df["Tenure"],
        "Age": df["Age"], "Germany": (df["Geography"] == "Germany").astype(int),
        "Female": (df["Gender"] == "Female").astype(int), "CreditScore_100": df["CreditScore"] / 100,
        "Salary_100k": df["EstimatedSalary"] / 1e5,
    })
    model = sm.Logit(df["Exited"], sm.add_constant(X)).fit(disp=False)
    res = pd.DataFrame({"Coefficient": model.params, "OddsRatio": np.exp(model.params),
                        "p_value": model.pvalues}).drop(index="const").reset_index(names="Feature")
    return model, res


def cv_auc(df: pd.DataFrame) -> dict:
    """5-fold CV AUC: behavioural features vs demographics-only (tests the project's thesis)."""
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.model_selection import cross_val_score
    behav = df[["IsActiveMember", "NumOfProducts", "HasCrCard", "Tenure", "Balance"]]
    demo = pd.DataFrame({"Age": df["Age"], "Female": (df["Gender"] == "Female").astype(int),
                         "Germany": (df["Geography"] == "Germany").astype(int),
                         "Spain": (df["Geography"] == "Spain").astype(int), "CreditScore": df["CreditScore"]})
    out = {}
    for name, X in [("Behavioural (engagement + products)", behav), ("Demographic only", demo),
                    ("Combined", pd.concat([behav, demo], axis=1))]:
        sc = cross_val_score(GradientBoostingClassifier(random_state=42), X, df["Exited"], cv=5, scoring="roc_auc")
        out[name] = (float(sc.mean()), float(sc.std()))
    return out
