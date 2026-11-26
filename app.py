"""Customer Engagement & Product Utilization Analytics for Retention Strategy
Streamlit dashboard  |  Author: Tej Patel
Run:  streamlit run app.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import analysis as an
from src import kpis
from src.data_loader import load_validated
from src.engagement import PROFILE_DEFINITIONS, PROFILE_ORDER, enrich, high_balance_threshold

st.set_page_config(page_title="Engagement & Retention Analytics", page_icon="🏦", layout="wide")

COLORS = {"Active Engaged": "#2A9D8F", "Active Low-Product": "#7FB7BE",
          "Inactive Disengaged": "#E9A03B", "Inactive High-Balance": "#C8443B"}
PCT = "{:.1%}"


@st.cache_data(show_spinner=False)
def get_raw():
    df, rep = load_validated()
    return df, rep.to_frame(), rep.all_passed


@st.cache_data(show_spinner=False)
def get_enriched(bal_thr: float, sal_thr: float):
    raw, _, _ = get_raw()
    return enrich(raw, balance_threshold=bal_thr, salary_threshold=sal_thr)


def fmt_pct(x):
    return f"{x:.1%}"


def style_fig(fig, h=380):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")
    fig.update_yaxes(gridcolor="#E6EAF0")
    return fig


# ------------------------------------------------------------------ sidebar
raw, validation_df, valid_ok = get_raw()
st.sidebar.title("🏦 Retention Analytics")
st.sidebar.caption("Author: Tej Patel")
page = st.sidebar.radio("Module", [
    "1. Overview & Data Validation",
    "2. Engagement vs Churn",
    "3. Product Utilization Impact",
    "4. High-Value Disengaged Detector",
    "5. Retention Strength Scoring",
    "6. Statistical Drivers",
    "7. Data Explorer",
])

st.sidebar.markdown("---")
st.sidebar.subheader("Filters")
default_bal = float(high_balance_threshold(raw))
bal_thr = st.sidebar.slider("High-balance threshold (€)", 0, int(raw["Balance"].max()), int(default_bal), 5_000,
                            help="Customers at/above this balance are treated as 'high-value'. Default = top quartile.")
sal_thr = st.sidebar.slider("High-salary threshold (€)", 0, 200_000, int(raw["EstimatedSalary"].quantile(.75)), 5_000)
data = get_enriched(float(bal_thr), float(sal_thr))

profiles = st.sidebar.multiselect("Engagement profile", PROFILE_ORDER, default=PROFILE_ORDER)
status = st.sidebar.radio("Activity status", ["All", "Active only", "Inactive only"], horizontal=True)
prod_rng = st.sidebar.slider("Number of products", 1, 4, (1, 4))
bal_rng = st.sidebar.slider("Balance range (€)", 0, int(raw["Balance"].max()), (0, int(raw["Balance"].max())), 5_000)
salary_rng = st.sidebar.slider("Estimated salary range (€)", 0, 200_000, (0, 200_000), 5_000)
geo = st.sidebar.multiselect("Geography", sorted(raw["Geography"].unique()), default=sorted(raw["Geography"].unique()))
gender = st.sidebar.multiselect("Gender", sorted(raw["Gender"].unique()), default=sorted(raw["Gender"].unique()))

f = data[
    data["EngagementProfile"].isin(profiles)
    & data["NumOfProducts"].between(*prod_rng)
    & data["Balance"].between(*bal_rng)
    & data["EstimatedSalary"].between(*salary_rng)
    & data["Geography"].isin(geo) & data["Gender"].isin(gender)
]
if status == "Active only":
    f = f[f["IsActiveMember"] == 1]
elif status == "Inactive only":
    f = f[f["IsActiveMember"] == 0]

st.sidebar.markdown("---")
st.sidebar.metric("Customers in view", f"{len(f):,}", f"{len(f)/len(data):.0%} of base", delta_color="off")
if f.empty:
    st.warning("No customers match the current filters. Please relax the filters in the sidebar.")
    st.stop()

# ------------------------------------------------------------------ pages
if page.startswith("1"):
    st.title("Customer Engagement & Product Utilization Analytics")
    st.caption("Retention strategy analytics for a European retail bank · France, Spain, Germany · Author: Tej Patel")
    er = kpis.engagement_retention_ratio(f)
    hb = kpis.high_balance_disengagement_rate(f)
    cc = kpis.credit_card_stickiness(f)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Customers", f"{len(f):,}")
    c2.metric("Churn rate", fmt_pct(f["Exited"].mean()), f"{f['Exited'].mean()-data['Exited'].mean():+.1%} vs base", delta_color="inverse")
    c3.metric("Engagement Retention Ratio", f"{er['churn_ratio_inactive_to_active']:.2f}x",
              help="Inactive churn ÷ active churn. >1 means disengagement drives churn.")
    c4.metric("High-Balance Disengagement", fmt_pct(hb["disengagement_rate"]) if hb["high_balance_customers"] else "n/a",
              help="Share of high-balance customers who are inactive.")
    c5.metric("Credit Card Stickiness", f"{cc['stickiness_score']:.3f}",
              help="Retention(card) ÷ Retention(no card). ~1.0 = card ownership has almost no retention effect.")

    st.subheader("KPI scorecard")
    pdi = kpis.product_depth_index(f)
    k1, k2 = st.columns([1, 1])
    with k1:
        st.dataframe(pd.DataFrame([
            ["Engagement Retention Ratio", f"{er['churn_ratio_inactive_to_active']:.2f}x",
             f"Inactive churn {fmt_pct(er['inactive_churn'])} vs active {fmt_pct(er['active_churn'])}"],
            ["Product Depth Index", f"{pdi['ProductDepthIndex'].max():.2f} (best tier)",
             "Retention by product count ÷ portfolio retention (see module 3)"],
            ["High-Balance Disengagement Rate", fmt_pct(hb["disengagement_rate"]) if hb["high_balance_customers"] else "n/a",
             f"{hb['inactive_high_balance']:,} of {hb['high_balance_customers']:,} high-balance customers are inactive"],
            ["Credit Card Stickiness Score", f"{cc['stickiness_score']:.3f}",
             f"Card churn {fmt_pct(cc['card_churn'])} vs no-card {fmt_pct(cc['no_card_churn'])}"],
            ["Relationship Strength Index", f"{f['RelationshipStrength'].mean():.1f} / 100 avg",
             "Composite of activity, product depth, card and tenure"],
        ], columns=["KPI", "Value", "Interpretation"]), hide_index=True, width="stretch")
    with k2:
        evc = an.engagement_vs_churn(f)
        fig = px.bar(evc, x="EngagementProfile", y="ChurnRate", color="EngagementProfile", color_discrete_map=COLORS,
                     text=evc["ChurnRate"].map(fmt_pct), category_orders={"EngagementProfile": PROFILE_ORDER},
                     title="Churn rate by engagement profile")
        fig.update_layout(showlegend=False, yaxis_tickformat=".0%", xaxis_title="")
        st.plotly_chart(style_fig(fig, 330), width="stretch")

    st.subheader("Step 1 · Data ingestion & validation")
    (st.success if valid_ok else st.error)(
        f"{'All' if valid_ok else 'Not all'} {len(validation_df)} validation checks passed on {len(raw):,} rows × {raw.shape[1]} columns.")
    with st.expander("View validation report"):
        st.dataframe(validation_df, hide_index=True, width="stretch")

elif page.startswith("2"):
    st.title("Engagement vs Churn")
    evc = an.engagement_vs_churn(f).set_index("EngagementProfile").reindex([p for p in PROFILE_ORDER if p in set(f["EngagementProfile"])]).reset_index()
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(evc, x="EngagementProfile", y="ChurnRate", color="EngagementProfile", color_discrete_map=COLORS,
                     text=evc["ChurnRate"].map(fmt_pct), title="Churn rate by profile")
        fig.update_layout(showlegend=False, yaxis_tickformat=".0%", xaxis_title="")
        st.plotly_chart(style_fig(fig), width="stretch")
    with c2:
        fig = go.Figure()
        fig.add_bar(x=evc["EngagementProfile"], y=evc["ShareOfCustomers"], name="Share of customers", marker_color="#8A94A6")
        fig.add_bar(x=evc["EngagementProfile"], y=evc["ShareOfChurners"], name="Share of churners", marker_color="#C8443B")
        fig.update_layout(barmode="group", yaxis_tickformat=".0%", title="Where do churners come from?")
        st.plotly_chart(style_fig(fig), width="stretch")

    er = kpis.engagement_retention_ratio(f)
    st.info(f"**Inactive members churn at {fmt_pct(er['inactive_churn'])} vs {fmt_pct(er['active_churn'])} for active members** "
            f"({er['churn_ratio_inactive_to_active']:.2f}× higher).")
    st.subheader("Engagement profile definitions")
    st.table(pd.DataFrame({"Profile": PROFILE_DEFINITIONS.keys(), "Definition": PROFILE_DEFINITIONS.values()}))
    st.dataframe(evc.style.format({"ChurnRate": PCT, "ShareOfCustomers": PCT, "ShareOfChurners": PCT}),
                 hide_index=True, width="stretch")

elif page.startswith("3"):
    st.title("Product Utilization Impact")
    pdi = kpis.product_depth_index(f)
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(pdi, x="NumOfProducts", y="ChurnRate", text=pdi["ChurnRate"].map(fmt_pct),
                     title="Churn rate by number of products")
        fig.update_traces(marker_color=["#2A9D8F" if r < f["Exited"].mean() else "#C8443B" for r in pdi["ChurnRate"]])
        fig.update_layout(yaxis_tickformat=".0%", xaxis=dict(type="category", title="Number of products"))
        st.plotly_chart(style_fig(fig), width="stretch")
    with c2:
        pm = an.product_mix_churn(f)
        fig = px.bar(pm, x="NumOfProducts", y="ChurnRate", color="Status", barmode="group", text=pm["ChurnRate"].map(lambda v: f"{v:.0%}"),
                     color_discrete_map={"Active": "#2A9D8F", "Inactive": "#E9A03B"}, title="Product depth × activity")
        fig.update_layout(yaxis_tickformat=".0%", xaxis=dict(type="category", title="Number of products"))
        st.plotly_chart(style_fig(fig), width="stretch")

    svm = an.single_vs_multi(f)
    c3, c4 = st.columns([1, 1])
    with c3:
        st.subheader("Single vs multi-product retention")
        st.dataframe(svm.style.format({"ChurnRate": PCT}), hide_index=True, width="stretch")
    with c4:
        st.subheader("Product Depth Index")
        st.dataframe(pdi.style.format({"ChurnRate": PCT, "RetentionRate": PCT, "ProductDepthIndex": "{:.2f}"}),
                     hide_index=True, width="stretch")
    st.warning("**Product depth is not linear.** Two products is the sweet spot; customers holding 3–4 products churn at "
               "extreme rates, so 'cross-sell more' should stop at the 2-product bundle until the 3+ product experience is diagnosed.")
    st.subheader("Credit card ownership")
    cc = kpis.credit_card_stickiness(f)
    st.write(f"Churn with card **{fmt_pct(cc['card_churn'])}** vs without **{fmt_pct(cc['no_card_churn'])}** → "
             f"stickiness score **{cc['stickiness_score']:.3f}** (≈1.0 = negligible effect).")

elif page.startswith("4"):
    st.title("High-Value Disengaged Customer Detector")
    st.caption(f"High-balance threshold: **€{bal_thr:,.0f}** · High-salary threshold: **€{sal_thr:,.0f}** (change in sidebar)")
    hb = kpis.high_balance_disengagement_rate(f)
    if hb["high_balance_customers"] == 0:
        st.warning("No high-balance customers in the current view.")
        st.stop()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("High-balance customers", f"{hb['high_balance_customers']:,}")
    c2.metric("…of which inactive", f"{hb['inactive_high_balance']:,}", fmt_pct(hb["disengagement_rate"]), delta_color="off")
    c3.metric("Churn: inactive high-balance", fmt_pct(hb["churn_rate_inactive_high_balance"]) if hb["inactive_high_balance"] else "n/a")
    c4.metric("Balance already lost", f"€{hb['balance_lost_inactive_high_balance']/1e6:,.1f}M")

    c5, c6 = st.columns(2)
    with c5:
        sample = f.sample(min(len(f), 3500), random_state=1)
        fig = px.scatter(sample, x="EstimatedSalary", y="Balance", color="EngagementProfile", color_discrete_map=COLORS,
                         opacity=.6, title="Salary vs balance (sample)", category_orders={"EngagementProfile": PROFILE_ORDER})
        fig.add_hline(y=bal_thr, line_dash="dash", line_color="#1F3A5F")
        st.plotly_chart(style_fig(fig, 420), width="stretch")
    with c6:
        bam = an.balance_activity_matrix(f)
        fig = px.imshow(bam, text_auto=".1%", color_continuous_scale="YlOrRd", aspect="auto", title="Churn: balance band × activity")
        st.plotly_chart(style_fig(fig, 420), width="stretch")

    st.subheader("Salary–balance mismatch detection")
    sbm = an.salary_balance_mismatch(f)
    st.dataframe(sbm.style.format({"ChurnRate": PCT, "AvgBalance": "€{:,.0f}", "AvgSalary": "€{:,.0f}"}), hide_index=True, width="stretch")

    st.subheader("🎯 At-risk premium customers (still with the bank)")
    st.caption("Inactive customers at/above the high-balance threshold who have **not yet churned**, sorted by balance.")
    ar = an.at_risk_premium(f)
    st.write(f"**{len(ar):,}** customers · **€{ar['Balance'].sum()/1e6:,.1f}M** balances at risk")
    st.dataframe(ar.head(200).style.format({"Balance": "€{:,.0f}", "EstimatedSalary": "€{:,.0f}", "RelationshipStrength": "{:.1f}"}),
                 hide_index=True, width="stretch")
    st.download_button("⬇ Download full at-risk list (CSV)", ar.to_csv(index=False).encode(), "at_risk_premium_customers.csv", "text/csv")

elif page.startswith("5"):
    st.title("Retention Strength Scoring")
    st.caption("Relationship Strength Index (RSI, 0-100) = 40% activity + 30% product depth + 20% tenure + 10% credit card")
    rsi = kpis.relationship_strength_summary(f)
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(rsi, x="RSIBand", y="ChurnRate", text=rsi["ChurnRate"].map(fmt_pct), title="Churn by Relationship Strength band",
                     color="ChurnRate", color_continuous_scale="RdYlGn_r")
        fig.update_layout(yaxis_tickformat=".0%", coloraxis_showscale=False, xaxis_title="")
        st.plotly_chart(style_fig(fig), width="stretch")
    with c2:
        st.plotly_chart(style_fig(px.histogram(f, x="RelationshipStrength", color=f["Exited"].map({0: "Retained", 1: "Churned"}),
                                               nbins=40, barmode="overlay", opacity=.65,
                                               color_discrete_map={"Retained": "#2A9D8F", "Churned": "#C8443B"},
                                               title="RSI distribution: retained vs churned")), width="stretch")
    st.subheader("Churn stability across tiers")
    tiers = an.churn_stability_across_tiers(f)
    st.plotly_chart(style_fig(px.imshow(tiers, text_auto=".1%", color_continuous_scale="YlOrRd", aspect="auto",
                                        title="Churn by RSI band × country"), 330), width="stretch")
    st.subheader("Engagement thresholds linked to retention")
    th = an.engagement_thresholds(f)
    if len(th):
        fig = go.Figure()
        fig.add_scatter(x=th["Threshold"], y=th["ChurnBelow"], name="Below threshold", mode="lines+markers", line_color="#C8443B")
        fig.add_scatter(x=th["Threshold"], y=th["ChurnAbove"], name="At/above threshold", mode="lines+markers", line_color="#2A9D8F")
        fig.update_layout(yaxis_tickformat=".0%", xaxis_title="RSI threshold", title="Churn above vs below each RSI cut-off")
        st.plotly_chart(style_fig(fig), width="stretch")
    st.subheader("Sticky customer profile")
    st.caption("Sticky = active member, exactly 2 products, tenure ≥ 3 years")
    sp = an.sticky_profile(f)
    st.dataframe(sp[["Segment", "Customers", "Churned", "ChurnRate"]].style.format({"ChurnRate": PCT}), hide_index=True, width="stretch")

    st.subheader("Score a single customer")
    c1, c2, c3, c4 = st.columns(4)
    a_act = c1.selectbox("Active member?", [1, 0], format_func=lambda v: "Yes" if v else "No")
    a_prod = c2.selectbox("Products", [1, 2, 3, 4], index=1)
    a_card = c3.selectbox("Has credit card?", [1, 0], format_func=lambda v: "Yes" if v else "No")
    a_ten = c4.slider("Tenure (yrs)", 0, 10, 5)
    from src.engagement import product_retention_scores
    pm = product_retention_scores(data)
    ps = (pm[a_prod] - min(pm.values())) / (max(pm.values()) - min(pm.values()))
    score = (40 * a_act + 30 * ps + 10 * a_card + 20 * a_ten / 10)
    hist_churn = data[(data["RelationshipStrength"] - score).abs() <= 5]["Exited"].mean()
    st.metric("Relationship Strength Index", f"{score:.1f} / 100", f"Similar-score customers churn at {fmt_pct(hist_churn)}", delta_color="off")

elif page.startswith("6"):
    st.title("Statistical Drivers of Churn")
    st.caption("Computed on the full customer base (not affected by sidebar filters).")
    sig = an.significance_table(data)
    st.plotly_chart(style_fig(px.bar(sig.sort_values("EffectSize"), x="EffectSize", y="Variable", orientation="h", color="Significant",
                                     color_discrete_map={True: "#2A9D8F", False: "#8A94A6"},
                                     title="Effect size vs churn (Cramér's V / rank-biserial)"), 460), width="stretch")
    st.dataframe(sig.style.format({"EffectSize": "{:.3f}", "p_value": "{:.2e}"}), hide_index=True, width="stretch")
    st.subheader("Multivariate logistic regression")
    _, lg = an.logistic_driver_model(data)
    st.dataframe(lg.style.format({"Coefficient": "{:.3f}", "OddsRatio": "{:.2f}", "p_value": "{:.3g}"}), hide_index=True, width="stretch")
    st.caption("Odds ratio < 1 lowers churn odds; > 1 raises them (other variables held constant).")
    with st.spinner("Cross-validating models…"):
        @st.cache_data(show_spinner=False)
        def _auc():
            return an.cv_auc(data)
        auc = _auc()
    st.subheader("Does behaviour beat demographics? (5-fold CV ROC-AUC)")
    st.dataframe(pd.DataFrame([(k, v[0], v[1]) for k, v in auc.items()], columns=["Feature set", "Mean AUC", "Std"])
                 .style.format({"Mean AUC": "{:.3f}", "Std": "{:.3f}"}), hide_index=True, width="stretch")

else:
    st.title("Data Explorer")
    st.dataframe(f.drop(columns=["Year"], errors="ignore").head(1000), width="stretch")
    st.download_button("⬇ Download filtered data (CSV)", f.to_csv(index=False).encode(), "filtered_customers.csv", "text/csv")
