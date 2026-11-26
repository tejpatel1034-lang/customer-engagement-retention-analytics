import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import pytest

from src import analysis as an
from src import kpis
from src.data_loader import load_validated, validate
from src.engagement import PROFILE_ORDER, enrich


@pytest.fixture(scope="module")
def raw():
    df, rep = load_validated()
    return df, rep


@pytest.fixture(scope="module")
def data(raw):
    return enrich(raw[0])


def test_validation_passes(raw):
    assert raw[1].all_passed
    assert len(raw[0]) == 10000


def test_validation_catches_bad_binary(raw):
    bad = raw[0].copy()
    bad.loc[0, "IsActiveMember"] = 5
    assert not validate(bad).all_passed


def test_profiles_exhaustive_and_exclusive(data):
    assert set(data["EngagementProfile"]) == set(PROFILE_ORDER)
    assert data["EngagementProfile"].notna().all()
    assert data["EngagementProfile"].value_counts().sum() == len(data)


def test_rsi_range_and_monotonic(data):
    assert data["RelationshipStrength"].between(0, 100).all()
    t = kpis.relationship_strength_summary(data)
    assert t["ChurnRate"].is_monotonic_decreasing


def test_inactive_churn_higher(data):
    r = kpis.engagement_retention_ratio(data)
    assert r["inactive_churn"] > r["active_churn"]


def test_product_depth_index_average(data):
    t = kpis.product_depth_index(data)
    weighted = (t["ProductDepthIndex"] * t["Customers"]).sum() / t["Customers"].sum()
    assert weighted == pytest.approx(1.0, abs=1e-9)


def test_at_risk_excludes_churned(data):
    ar = an.at_risk_premium(data)
    assert not ar.empty
    merged = ar.merge(data[["CustomerId", "Exited", "IsActiveMember", "HighBalance"]], on="CustomerId")
    assert (merged["Exited"] == 0).all() and (merged["IsActiveMember"] == 0).all() and (merged["HighBalance"] == 1).all()


def test_custom_threshold(raw):
    d = enrich(raw[0], balance_threshold=200_000)
    assert d["HighBalance"].sum() < enrich(raw[0])["HighBalance"].sum()
