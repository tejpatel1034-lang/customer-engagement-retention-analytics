"""Build the Research Paper and Executive Summary (.docx) from reports/results.json.

Usage:  python scripts/run_analysis.py && python scripts/build_reports.py
"""
from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "reports" / "results.json").read_text())
FIG = ROOT / "reports" / "figures"
AUTHOR = "Tej Patel"
PROJECT = "Customer Engagement & Product Utilization Analytics for Retention Strategy"
NAVY = RGBColor(0x1F, 0x3A, 0x5F)

# ---------------------------------------------------------------- numbers
P = {p["EngagementProfile"]: p for p in R["profiles"]}
PD = {p["NumOfProducts"]: p for p in R["product_depth"]}
SVM = {p["ProductSegment"]: p for p in R["single_vs_multi"]}
K = R["kpis"]
ER, HB, CC = K["Engagement Retention Ratio"], K["High-Balance Disengagement Rate"], K["Credit Card Stickiness Score"]
LG = {x["Feature"]: x for x in R["logit"]}
AUC = R["auc"]
RSI = {x["RSIBand"]: x for x in R["rsi"]}
STK = {x["StickyCustomer"]: x for x in R["sticky"]}
SB = {x["SalaryBalanceFlag"]: x for x in R["salary_balance"]}
overall = R["overall_churn"]
pc = lambda v, d=1: f"{v*100:.{d}f}%"
eur = lambda v: f"€{v:,.0f}"
inactive_share_of_churn = P["Inactive Disengaged"]["ShareOfChurners"] + P["Inactive High-Balance"]["ShareOfChurners"]


# ---------------------------------------------------------------- helpers
def base_doc(margins=1.0):
    d = Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Inches(margins)
        s.top_margin = s.bottom_margin = Inches(margins)
    st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.12
    for name, size in [("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)]:
        h = d.styles[name]; h.font.name = "Calibri"; h.font.size = Pt(size); h.font.bold = True; h.font.color.rgb = NAVY
        h.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        h.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10); h.paragraph_format.space_after = Pt(4)
        h.paragraph_format.keep_with_next = True
    return d


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hex_fill); tcPr.append(sh)


def para(d, text="", bold=False, italic=False, size=None, align=None, color=None, after=None):
    p = d.add_paragraph(); run = p.add_run(text); run.bold = bold; run.italic = italic
    if size: run.font.size = Pt(size)
    if color: run.font.color.rgb = color
    if align: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p


def rich(d, parts, style=None):
    """parts: list of (text, bold) tuples."""
    p = d.add_paragraph(style=style)
    for t, b in parts:
        r = p.add_run(t); r.bold = b
    return p


def bullet(d, text, bold_lead=None):
    p = d.add_paragraph(style="List Bullet")
    if bold_lead:
        p.add_run(bold_lead).bold = True
    p.add_run(text); p.paragraph_format.space_after = Pt(3)
    return p


def table(d, header, rows, widths=None, font=9.5, align_right_from=1):
    t = d.add_table(rows=1, cols=len(header)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]; c.text = ""; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(font)
        r.font.color.rgb = RGBColor(255, 255, 255); shade(c, "1F3A5F")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""; p = cells[i].paragraphs[0]; r = p.add_run(str(v)); r.font.size = Pt(font)
            if i >= align_right_from: p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if ri % 2 == 1: shade(cells[i], "F3F6FA")
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths): row.cells[i].width = Inches(w)
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(d, name, caption, width=6.0):
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(FIG / name), width=Inches(width))
    c = para(d, caption, italic=True, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
    return c


def footer(d, text):
    for s in d.sections:
        p = s.footer.paragraphs[0]; p.text = text; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs: r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(0x6B, 0x75, 0x85)


# ================================================================= RESEARCH PAPER
def research_paper():
    d = base_doc()
    para(d, "RESEARCH PAPER", bold=True, size=10, color=RGBColor(0x2A, 0x9D, 0x8F), after=2)
    para(d, PROJECT, bold=True, size=22, color=NAVY, after=6)
    para(d, f"Author: {AUTHOR}", size=11.5, after=0)
    para(d, "Dataset: European Bank customer base (10,000 customers · France, Spain, Germany)", size=10, color=RGBColor(0x55, 0x5F, 0x6E), after=12)

    d.add_heading("Abstract", 1)
    d.add_paragraph(
        f"Banks hold rich data on how customers use products, yet retention programmes often rely on demographics or "
        f"account balance. This study examines whether customer engagement and product utilisation explain churn in a "
        f"10,000-customer European retail bank portfolio with an overall churn rate of {pc(overall)}. Inactive members churn at "
        f"{pc(ER['inactive_churn'])} versus {pc(ER['active_churn'])} for active members ({ER['churn_ratio_inactive_to_active']:.2f}× higher). "
        f"Product depth has a non-linear relationship with retention: two-product customers churn at only {pc(PD[2]['ChurnRate'])}, "
        f"while single-product customers churn at {pc(PD[1]['ChurnRate'])} and customers with three or four products churn at "
        f"{pc(PD[3]['ChurnRate'])} and {pc(PD[4]['ChurnRate'])}. High balances do not guarantee loyalty: half of all high-balance customers "
        f"({pc(HB['disengagement_rate'])}) are inactive and churn at {pc(HB['churn_rate_inactive_high_balance'])}. A composite Relationship Strength Index "
        f"(RSI) separates churn from {pc(RSI['Weak (0-25)']['ChurnRate'])} in the weakest band to {pc(RSI['Very Strong (75-100)']['ChurnRate'])} in the strongest. "
        f"Cross-validated models show that behavioural features (AUC {AUC['Behavioural (engagement + products)'][0]:.3f}) are as predictive as demographics "
        f"(AUC {AUC['Demographic only'][0]:.3f}), and that combining both gives the best performance (AUC {AUC['Combined'][0]:.3f}). "
        f"We translate these findings into targeted retention recommendations.")
    rich(d, [("Keywords: ", True), ("customer churn, engagement, product utilisation, retail banking, relationship strength, retention strategy", False)])

    d.add_heading("1. Introduction and Background", 1)
    d.add_paragraph(
        "Customer behaviour and engagement, not only demographics, shape long-term retention in banking. Customers can look financially "
        "strong, with a high balance or salary, and still leave because of low engagement, limited product adoption or a shallow relationship "
        "with the bank. Understanding how customers use banking products is essential for designing cross-sell strategies, loyalty programmes "
        "and engagement-driven retention initiatives.")
    d.add_heading("1.1 Problem statement", 2)
    d.add_paragraph("Despite holding engagement and product-usage data, banks often lack:")
    for t in ["Quantitative insight into which behaviours drive retention.",
              "Clarity on whether product depth reduces churn.",
              "Evidence on whether high balances alone ensure loyalty."]:
        bullet(d, t)
    d.add_paragraph("As a result, retention strategies are frequently generic and misaligned with actual customer behaviour.")
    d.add_heading("1.2 Objectives", 2)
    rich(d, [("Primary: ", True), ("(1) evaluate the relationship between engagement and churn; (2) measure the retention impact of product count and product mix; "
                                  "(3) identify disengaged yet high-value customers.", False)])
    rich(d, [("Secondary: ", True), ("(1) support engagement-driven retention strategies; (2) improve product bundling decisions; "
                                    "(3) reduce silent churn among premium customers.", False)])

    d.add_heading("2. Data and Methodology", 1)
    d.add_heading("2.1 Dataset", 2)
    d.add_paragraph("The dataset contains 10,000 customer records with 13 analytical fields: CustomerId, Surname, CreditScore, Geography "
                    "(France, Spain, Germany), Gender, Age, Tenure, Balance, NumOfProducts, HasCrCard, IsActiveMember, EstimatedSalary and "
                    "Exited (churn target). An additional constant Year column (2025) is present and ignored in modelling.")
    d.add_heading("2.2 Analytical pipeline", 2)
    steps = [
        ("Data ingestion & validation. ", "Sixteen automated checks cover schema, nulls, duplicate IDs, binary-variable consistency, value ranges and churn-label sanity. All checks passed."),
        ("Engagement classification. ", "Each customer is placed in exactly one profile: Active Engaged (active, 2+ products), Active Low-Product (active, 1 product), "
                                       f"Inactive Disengaged (inactive, balance below threshold) and Inactive High-Balance (inactive, balance ≥ {eur(R['high_balance_threshold'])}, the top quartile)."),
        ("Product utilisation analysis. ", "Churn by number of products, single- versus multi-product retention, and product depth × activity."),
        ("Financial commitment vs engagement. ", "Balance-band × activity cross-analysis, salary–balance mismatch flags and identification of at-risk premium customers."),
        ("Retention strength assessment. ", "A 0–100 Relationship Strength Index (40% activity, 30% product depth, 20% tenure, 10% credit card), sticky-customer profiles, "
                                           "churn stability across tiers and threshold scans."),
        ("Statistical validation. ", "Chi-square and Mann–Whitney tests with effect sizes, a multivariate logistic regression, and 5-fold cross-validated gradient-boosting AUC for behavioural versus demographic features."),
    ]
    for i, (a, b) in enumerate(steps, 1):
        p = d.add_paragraph(style="List Number"); p.add_run(a).bold = True; p.add_run(b); p.paragraph_format.space_after = Pt(3)
    d.add_heading("2.3 Key performance indicators", 2)
    table(d, ["KPI", "Definition", "Value"], [
        ["Engagement Retention Ratio", "Inactive churn ÷ active churn", f"{ER['churn_ratio_inactive_to_active']:.2f}×"],
        ["Product Depth Index", "Retention of product-count group ÷ portfolio retention", f"2 products: {PD[2]['ProductDepthIndex']:.2f}"],
        ["High-Balance Disengagement Rate", "Share of high-balance customers who are inactive", pc(HB["disengagement_rate"])],
        ["Credit Card Stickiness Score", "Retention(card) ÷ Retention(no card)", f"{CC['stickiness_score']:.3f}"],
        ["Relationship Strength Index", "Composite 0–100 engagement & product score", f"Weak→Strong: {pc(RSI['Weak (0-25)']['ChurnRate'],0)}→{pc(RSI['Very Strong (75-100)']['ChurnRate'],0)} churn"],
    ], widths=[2.0, 3.0, 1.5], align_right_from=2)

    d.add_heading("3. Results", 1)
    d.add_heading("3.1 Engagement and churn", 2)
    d.add_paragraph(
        f"Active members churn at {pc(ER['active_churn'])}, inactive members at {pc(ER['inactive_churn'])}. Using the four engagement profiles, the spread is wider: "
        f"Active Engaged customers churn at {pc(P['Active Engaged']['ChurnRate'])}, while Inactive High-Balance customers churn at {pc(P['Inactive High-Balance']['ChurnRate'])}. "
        f"The two inactive profiles represent {pc(P['Inactive Disengaged']['ShareOfCustomers'] + P['Inactive High-Balance']['ShareOfCustomers'],0)} of customers but "
        f"{pc(inactive_share_of_churn,0)} of all churners.")
    table(d, ["Profile", "Customers", "Churned", "Churn rate", "Share of churners"],
          [[k, f"{P[k]['Customers']:,}", f"{P[k]['Churned']:,}", pc(P[k]["ChurnRate"]), pc(P[k]["ShareOfChurners"])]
           for k in ["Active Engaged", "Active Low-Product", "Inactive Disengaged", "Inactive High-Balance"]],
          widths=[2.0, 1.0, 1.0, 1.1, 1.4])
    figure(d, "01_engagement_profile_churn.png", "Figure 1. Churn rate by engagement profile.", 5.4)

    d.add_heading("3.2 Product utilisation", 2)
    d.add_paragraph(
        f"Multi-product customers (2+ products) churn at {pc(SVM['Multi-product']['ChurnRate'])} versus {pc(SVM['Single-product']['ChurnRate'])} for single-product customers. "
        f"However, the effect is not monotonic. Two products is the retention sweet spot ({pc(PD[2]['ChurnRate'])} churn, Product Depth Index {PD[2]['ProductDepthIndex']:.2f}), "
        f"whereas customers with three products churn at {pc(PD[3]['ChurnRate'])} and all {PD[4]['Customers']} customers with four products have left. "
        f"These groups are small (n = {PD[3]['Customers'] + PD[4]['Customers']}) but the signal is extreme, suggesting that over-selling or product-fit problems may lie behind deep bundles.")
    table(d, ["Products", "Customers", "Churn rate", "Retention", "Product Depth Index"],
          [[str(k), f"{PD[k]['Customers']:,}", pc(PD[k]["ChurnRate"]), pc(PD[k]["RetentionRate"]), f"{PD[k]['ProductDepthIndex']:.2f}"] for k in [1, 2, 3, 4]],
          widths=[1.0, 1.2, 1.2, 1.2, 1.6])
    figure(d, "02_products_churn.png", "Figure 2. Churn rate by number of products.", 4.9)
    figure(d, "03_product_activity_mix.png", "Figure 3. Product depth × activity status. Activity lowers churn within every product group except four-product holders.", 5.2)
    d.add_paragraph(
        f"Credit-card ownership is not a retention lever in this portfolio: churn is {pc(CC['card_churn'])} for card holders and {pc(CC['no_card_churn'])} for non-holders "
        f"(Credit Card Stickiness Score {CC['stickiness_score']:.3f}; chi-square p = 0.49).")

    d.add_heading("3.3 Financial commitment versus engagement", 2)
    d.add_paragraph(
        f"The top quartile of balances (≥ {eur(R['high_balance_threshold'])}, {HB['high_balance_customers']:,} customers) is not loyal by default. "
        f"{pc(HB['disengagement_rate'])} of these customers ({HB['inactive_high_balance']:,}) are inactive, and they churn at {pc(HB['churn_rate_inactive_high_balance'])} "
        f"compared with {pc(HB['churn_rate_active_high_balance'])} for active high-balance customers. Overall, high-balance customers churn at {pc(HB['churn_rate_high_balance'])}, "
        f"above the portfolio average of {pc(overall)}. The balances of inactive high-balance customers who have already churned total {eur(HB['balance_lost_inactive_high_balance'])}.")
    figure(d, "04_balance_activity_heatmap.png", "Figure 4. Churn by balance band and activity status.", 4.2)
    d.add_paragraph(
        f"Salary–balance mismatch was tested with two flags. Customers with a high salary but zero balance churn at {pc(SB['High salary, zero balance']['ChurnRate'])} "
        f"(lower than average, possibly because they use the bank for salary only), while customers with a high balance but below-median salary churn at "
        f"{pc(SB['High balance, below-median salary']['ChurnRate'])}, slightly above the aligned group ({pc(SB['Aligned']['ChurnRate'])}). The mismatch flags are weak signals compared with activity status.")
    d.add_paragraph(
        f"The at-risk premium segment, defined as inactive high-balance customers who have not yet churned, contains {R['at_risk_count']:,} customers holding {eur(R['at_risk_balance'])} in balances. "
        f"The dashboard exports this list for outreach.")
    figure(d, "07_salary_balance_scatter.png", "Figure 5. Salary versus balance by engagement profile.", 5.2)

    d.add_heading("3.4 Retention strength", 2)
    d.add_paragraph(
        f"The Relationship Strength Index ranks customers coherently: churn falls from {pc(RSI['Weak (0-25)']['ChurnRate'])} (weak band, n = {RSI['Weak (0-25)']['Customers']}) to "
        f"{pc(RSI['Moderate (25-50)']['ChurnRate'])}, {pc(RSI['Strong (50-75)']['ChurnRate'])} and {pc(RSI['Very Strong (75-100)']['ChurnRate'])} in the strongest band, and the ordering holds in all three countries. "
        f"Germany has consistently higher churn at every RSI tier. “Sticky” customers (active, exactly two products, tenure ≥ 3 years) churn at only {pc(STK[1]['ChurnRate'])} "
        f"({STK[1]['Customers']:,} customers) compared with {pc(STK[0]['ChurnRate'])} for everyone else. Threshold scanning shows the largest churn gap at the lowest RSI tier; above an RSI of about 50 the gap between customers below and above the cut-off stays at roughly 14-17 percentage points.")
    figure(d, "05_relationship_strength.png", "Figure 6. Churn by Relationship Strength band and churn stability across countries.", 6.2)
    figure(d, "06_threshold_scan.png", "Figure 7. Churn above versus below each RSI threshold.", 4.8)

    d.add_heading("3.5 Statistical validation", 2)
    d.add_paragraph(
        f"All relationships above were tested. Activity status, number of products, engagement profile and RSI are strongly associated with churn (p < 0.001); "
        f"tenure, estimated salary and credit-card ownership are not significant. Age is the single strongest univariate correlate. In the multivariate logistic regression, "
        f"after controlling for age, geography, gender, credit score, salary, balance and tenure, active membership reduces the odds of churn by {pc(1-LG['IsActiveMember']['OddsRatio'],0)} "
        f"(OR {LG['IsActiveMember']['OddsRatio']:.2f}), holding exactly two products reduces them by {pc(1-LG['Products_2']['OddsRatio'],0)} (OR {LG['Products_2']['OddsRatio']:.2f}), "
        f"and holding three or more products raises them {LG['Products_3plus']['OddsRatio']:.1f}-fold. High balance (p = {LG['HighBalance']['p_value']:.2f}) and credit card (p = {LG['HasCrCard']['p_value']:.2f}) "
        f"have no independent effect.")
    figure(d, "09_odds_ratios.png", "Figure 8. Logistic regression odds ratios with 95% confidence intervals.", 5.2)
    d.add_paragraph(
        f"To test the thesis that behaviour matters more than demographics, we compared 5-fold cross-validated gradient-boosting models. Behavioural features reached an AUC of "
        f"{AUC['Behavioural (engagement + products)'][0]:.3f}, demographic features {AUC['Demographic only'][0]:.3f}, and the combination {AUC['Combined'][0]:.3f}.")
    figure(d, "10_auc_comparison.png", "Figure 9. Predictive value of behavioural, demographic and combined features.", 4.6)

    d.add_heading("4. Discussion", 1)
    for lead, txt in [
        ("Engagement is a first-order retention driver. ", f"Inactivity nearly doubles churn and remains a strong effect after controls. Activity should be tracked and managed as a leading indicator of attrition."),
        ("More products is not always better. ", "The benefit comes from the second product. Three- and four-product customers are a distress signal, and bundling decisions should cap at the 2-product core until the cause is diagnosed."),
        ("Balance is not loyalty. ", "A high balance without activity is a liability: it is the group where the most money walks out, quietly."),
        ("Behaviour and demographics are complementary, not competing. ", "Behavioural features are as predictive as demographics, but the best model uses both. Age and geography (notably Germany) should be used to prioritise and tailor engagement actions, not replaced by them."),
        ("Credit cards are not a stickiness tool here. ", "Card ownership shows no measurable retention effect, so card-led loyalty spend should be tested before scaling."),
    ]:
        bullet(d, txt, lead)

    d.add_heading("5. Recommendations", 1)
    recs = [
        ("Launch a premium re-engagement programme. ", f"Contact the {R['at_risk_count']:,} inactive high-balance customers (list exported from the dashboard) with relationship-manager outreach and value-based offers, ranked by balance."),
        ("Build the two-product habit. ", f"Prioritise cross-sell for single-product customers ({pc(PD[1]['ChurnRate'])} churn) toward a well-fitted second product, ideally one that drives regular activity."),
        ("Investigate 3+ product customers. ", "Run a service-quality and mis-selling review of three- and four-product holders before any further bundling."),
        ("Make activity the early-warning KPI. ", "Trigger win-back journeys when active customers lapse, and monitor the Relationship Strength Index monthly; focus on moving customers out of RSI < 50."),
        ("Segment actions by market. ", "Germany churns far more at every engagement tier and merits a dedicated diagnostic."),
        ("Do not rely on credit-card or salary-based loyalty levers alone. ", "Both show negligible independent retention effects in this data."),
    ]
    for i, (a, b) in enumerate(recs, 1):
        p = d.add_paragraph(style="List Number"); p.add_run(a).bold = True; p.add_run(b); p.paragraph_format.space_after = Pt(3)

    d.add_heading("6. Limitations", 1)
    for t in ["The data are a single cross-sectional snapshot; results show association, not causation. Controlled pilots are needed to confirm that raising activity or product count reduces churn.",
              f"The 3- and 4-product groups are small (n = {PD[3]['Customers'] + PD[4]['Customers']}); their extreme churn rates should be validated on more data.",
              "The RSI weights are expert-defined; its product component uses observed retention by product count, so RSI-versus-churn comparisons are in-sample and somewhat optimistic.",
              "IsActiveMember is a bank-defined flag whose precise definition and timing relative to churn are unknown, so some reverse causality is possible (customers preparing to leave may first become inactive).",
              "The high-balance and high-salary thresholds are quartile-based and adjustable in the dashboard."]:
        bullet(d, t)

    d.add_heading("7. Conclusion", 1)
    d.add_paragraph("This project reframes customer churn from a behavioural and relationship-strength perspective. By focusing on engagement and product utilisation "
                    "alongside demographics, it provides actionable insights for retention strategy design, product optimisation and customer loyalty enhancement.")

    d.add_heading("Appendix A. Reproducibility", 1)
    d.add_paragraph("All results can be reproduced with: pip install -r requirements.txt; python scripts/run_analysis.py; python scripts/build_reports.py; streamlit run app.py. "
                    f"Source: github.com/<your-username>/customer-engagement-retention-analytics. Author: {AUTHOR}.")
    footer(d, f"{PROJECT} · {AUTHOR}")
    out = ROOT / "reports" / "Research_Paper_Customer_Engagement_Retention.docx"
    d.save(out); return out


# ================================================================= EXECUTIVE SUMMARY
def executive_summary():
    d = base_doc(0.9)
    para(d, "EXECUTIVE SUMMARY · FOR GOVERNMENT STAKEHOLDERS", bold=True, size=9.5, color=RGBColor(0x2A, 0x9D, 0x8F), after=2)
    para(d, "Keeping Bank Customers: What Engagement and Product Use Tell Us", bold=True, size=19, color=NAVY, after=2)
    para(d, f"{PROJECT} · Prepared by {AUTHOR}", size=10, color=RGBColor(0x55, 0x5F, 0x6E), after=10)

    d.add_heading("Why this matters", 2)
    d.add_paragraph(f"We analysed 10,000 retail customers of a European bank across France, Spain and Germany. {pc(overall,0)} of them left the bank. "
                    "Understanding why is important for financial stability, consumer outcomes and the effectiveness of customer-protection and loyalty measures. "
                    "We examined how customers behave, how many products they use and how much they hold, rather than only who they are.")

    d.add_heading("Headline findings", 2)
    for lead, t in [
        ("Disengaged customers leave far more often. ", f"Inactive customers leave at {pc(ER['inactive_churn'],0)} versus {pc(ER['active_churn'],0)} for active ones, and make up about {pc(inactive_share_of_churn,0)} of all departures."),
        ("Two products is the sweet spot. ", f"Customers with two products leave at only {pc(PD[2]['ChurnRate'])}; single-product customers at {pc(PD[1]['ChurnRate'])}. But those with three or more products leave at {pc(PD[3]['ChurnRate'],0)} or higher, which warrants a service and product-fit review."),
        ("A large balance does not mean loyalty. ", f"Half of high-balance customers are inactive, and they leave at {pc(HB['churn_rate_inactive_high_balance'],0)}. {R['at_risk_count']:,} such customers, holding €{R['at_risk_balance']/1e6:,.0f}M, are still with the bank and can be reached now."),
        ("Credit cards and salary levels do not predict loyalty. ", "They show no meaningful independent effect on retention."),
        ("Behaviour and demographics work best together. ", f"Models using behaviour alone and demographics alone predict churn equally well (AUC ≈ {AUC['Behavioural (engagement + products)'][0]:.2f}); combined they reach {AUC['Combined'][0]:.2f}. Older customers and those in Germany are at higher risk at every engagement level."),
    ]:
        bullet(d, t, lead)

    d.add_heading("At a glance", 2)
    table(d, ["Customer group", "Share of customers", "Churn rate"],
          [[k, pc(P[k]["ShareOfCustomers"], 0), pc(P[k]["ChurnRate"])] for k in ["Active Engaged", "Active Low-Product", "Inactive Disengaged", "Inactive High-Balance"]],
          widths=[3.0, 1.8, 1.4], font=10)
    figure(d, "01_engagement_profile_churn.png", "Churn rate by engagement profile.", 4.5)

    d.add_heading("Recommended actions", 2)
    for i, t in enumerate([
        "Run a targeted re-engagement programme for inactive high-balance customers, prioritised by balance.",
        "Encourage a well-fitted second product for single-product customers; pause further bundling beyond two products until 3+ product churn is explained.",
        "Adopt customer activity and the Relationship Strength Index as monthly early-warning indicators, with automatic win-back triggers.",
        "Commission a market-specific review of Germany, where churn is higher at every engagement tier.",
        "Pilot interventions as controlled trials to confirm cause and effect before national scaling."], 1):
        p = d.add_paragraph(style="List Number"); p.add_run(t); p.paragraph_format.space_after = Pt(3)

    d.add_heading("Caveats", 2)
    d.add_paragraph("The data are a one-time snapshot, so findings show strong associations, not proven causes. Groups with three or four products are small. "
                    "An interactive dashboard and full research paper accompany this summary for detailed exploration.")
    footer(d, f"Executive Summary · {AUTHOR}")
    out = ROOT / "reports" / "Executive_Summary_Government_Stakeholders.docx"
    d.save(out); return out


if __name__ == "__main__":
    print(research_paper()); print(executive_summary())
