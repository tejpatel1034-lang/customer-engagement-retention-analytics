"""Step 1 - Data Ingestion & Validation."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "European_Bank.csv"

EXPECTED_COLUMNS = [
    "CustomerId", "Surname", "CreditScore", "Geography", "Gender", "Age",
    "Tenure", "Balance", "NumOfProducts", "HasCrCard", "IsActiveMember",
    "EstimatedSalary", "Exited",
]
BINARY_COLUMNS = ["HasCrCard", "IsActiveMember", "Exited"]


@dataclass
class ValidationReport:
    """Collects the outcome of every validation check."""
    rows: int = 0
    columns: int = 0
    checks: list = field(default_factory=list)

    def add(self, name: str, passed: bool, detail: str = "") -> None:
        self.checks.append((name, bool(passed), detail))

    @property
    def all_passed(self) -> bool:
        return all(p for _, p, _ in self.checks)

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.checks, columns=["Check", "Passed", "Detail"])


def load_data(path=None) -> pd.DataFrame:
    """Load the European Bank customer dataset."""
    return pd.read_csv(path or DATA_PATH)


def validate(df: pd.DataFrame) -> ValidationReport:
    """Validate engagement / product fields, binary consistency and churn labels."""
    r = ValidationReport(rows=len(df), columns=df.shape[1])

    missing_cols = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    r.add("All expected columns present", not missing_cols,
          f"missing: {missing_cols}" if missing_cols else f"{len(EXPECTED_COLUMNS)}/{len(EXPECTED_COLUMNS)} columns found")
    if missing_cols:
        return r

    nulls = int(df[EXPECTED_COLUMNS].isna().sum().sum())
    r.add("No missing values", nulls == 0, f"{nulls} nulls")
    r.add("CustomerId is unique", df["CustomerId"].is_unique, f"{int(df['CustomerId'].duplicated().sum())} duplicates")
    r.add("No duplicate rows", not df.duplicated().any(), f"{int(df.duplicated().sum())} duplicates")

    for c in BINARY_COLUMNS:
        bad = ~df[c].isin([0, 1])
        r.add(f"Binary consistency: {c} in {{0,1}}", not bad.any(), f"{int(bad.sum())} invalid values")

    r.add("NumOfProducts within 1-4", df["NumOfProducts"].between(1, 4).all(),
          f"range {df['NumOfProducts'].min()}-{df['NumOfProducts'].max()}")
    r.add("Balance non-negative", (df["Balance"] >= 0).all(), f"min {df['Balance'].min():,.2f}")
    r.add("EstimatedSalary positive", (df["EstimatedSalary"] > 0).all(), f"min {df['EstimatedSalary'].min():,.2f}")
    r.add("Tenure within 0-10 years", df["Tenure"].between(0, 10).all(),
          f"range {df['Tenure'].min()}-{df['Tenure'].max()}")
    r.add("Age plausible (18-100)", df["Age"].between(18, 100).all(), f"range {df['Age'].min()}-{df['Age'].max()}")
    r.add("Geography in {France, Spain, Germany}", df["Geography"].isin(["France", "Spain", "Germany"]).all(),
          ", ".join(sorted(df["Geography"].unique())))
    r.add("Gender in {Male, Female}", df["Gender"].isin(["Male", "Female"]).all(), ", ".join(sorted(df["Gender"].unique())))

    churn = df["Exited"].mean()
    r.add("Churn label plausible (5%-50% positive)", 0.05 < churn < 0.5, f"churn rate {churn:.2%}")
    r.add("Churn label has both classes", df["Exited"].nunique() == 2, f"classes {sorted(df['Exited'].unique())}")
    return r


def load_validated(path=None):
    df = load_data(path)
    return df, validate(df)
