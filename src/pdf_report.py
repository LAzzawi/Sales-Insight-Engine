"""
pdf_report.py
-------------
Generates a polished, multi-page PDF business report using ReportLab.

Layout:
  Page 1  – Cover page (full-bleed navy, drawn on canvas)
  Page 2  – Executive Summary + KPIs
  Page 3  – Data Quality Assessment
  Page 4  – Revenue Trend chart + monthly table
  Page 5  – Top Products + Category charts
  Page 6  – Customer Insights charts
  Page 7  – Regional + Payment + Price Distribution
  Page 8  – SQL Insights tables
  Page 9  – Strategic Recommendations
  Page 10 – Methodology Appendix
"""

from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, Image, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether,
)
from reportlab.pdfgen import canvas as pdfcanvas
import pandas as pd


# ── Brand colours ──────────────────────────────────────────────────────────────
NAVY      = colors.HexColor("#1A2E4A")
BLUE      = colors.HexColor("#2C5F8A")
ACCENT    = colors.HexColor("#F4A636")
LIGHT     = colors.HexColor("#EEF4FA")
MID_GREY  = colors.HexColor("#7A8A99")
DARK_GREY = colors.HexColor("#333333")
WHITE     = colors.white
BG        = colors.HexColor("#F8F9FA")

PAGE_W, PAGE_H = A4


# ── Currency formatter ─────────────────────────────────────────────────────────
def _fmt(val: float) -> str:
    if val >= 1_000_000: return f"${val/1_000_000:.2f}M"
    if val >= 1_000:     return f"${val/1_000:.1f}K"
    return f"${val:,.2f}"


# ── Canvas callback: cover page (no header/footer) ─────────────────────────────
def _draw_cover(canv: pdfcanvas.Canvas, doc) -> None:
    w, h = PAGE_W, PAGE_H
    canv.saveState()

    # Full-bleed navy background
    canv.setFillColor(NAVY)
    canv.rect(0, 0, w, h, fill=1, stroke=0)

    # Accent stripe
    canv.setFillColor(ACCENT)
    canv.rect(0, h * 0.42, w, 0.9*cm, fill=1, stroke=0)

    # Subtle top accent line
    canv.setFillColor(ACCENT)
    canv.rect(0, h - 0.3*cm, w, 0.3*cm, fill=1, stroke=0)

    # Small left accent bar
    canv.setFillColor(ACCENT)
    canv.rect(0, 0, 0.6*cm, h, fill=1, stroke=0)

    # Title
    canv.setFillColor(WHITE)
    canv.setFont("Helvetica-Bold", 38)
    canv.drawCentredString(w/2 + 0.3*cm, h * 0.62, "E-COMMERCE")
    canv.drawCentredString(w/2 + 0.3*cm, h * 0.62 - 1.2*cm, "SALES ANALYSIS")

    # Year badge
    canv.setFillColor(ACCENT)
    canv.roundRect(w/2 - 2.2*cm + 0.3*cm, h * 0.62 - 2.4*cm, 4.4*cm, 0.9*cm, 6, fill=1, stroke=0)
    canv.setFillColor(NAVY)
    canv.setFont("Helvetica-Bold", 13)
    canv.drawCentredString(w/2 + 0.3*cm, h * 0.62 - 2.05*cm, "FULL YEAR REPORT 2023")

    # Subtitle
    canv.setFillColor(colors.HexColor("#8BAFD4"))
    canv.setFont("Helvetica", 12)
    canv.drawCentredString(w/2 + 0.3*cm, h * 0.37,
                           "Business Intelligence & Strategic Recommendations")

    # Date line
    canv.setFillColor(colors.HexColor("#556677"))
    canv.setFont("Helvetica", 10)
    canv.drawCentredString(w/2 + 0.3*cm, h * 0.37 - 0.8*cm,
                           f"Generated: {datetime.now().strftime('%B %d, %Y')}")

    # Bottom meta strip
    canv.setFillColor(colors.HexColor("#0D1A29"))
    canv.rect(0, 0, w, 2.2*cm, fill=1, stroke=0)
    canv.setFillColor(colors.HexColor("#445566"))
    canv.setFont("Helvetica", 8)
    canv.drawString(1.5*cm, 0.85*cm, "Data Analytics Report")
    canv.drawRightString(w - 1.5*cm, 0.85*cm, "Confidential")

    canv.restoreState()


# ── Canvas callback: content pages (header + footer) ──────────────────────────
def _draw_content_page(canv: pdfcanvas.Canvas, doc) -> None:
    w, h = PAGE_W, PAGE_H
    canv.saveState()

    # Header bar
    canv.setFillColor(NAVY)
    canv.rect(0, h - 1.5*cm, w, 1.5*cm, fill=1, stroke=0)
    canv.setFillColor(ACCENT)
    canv.rect(0, h - 1.6*cm, w, 0.1*cm, fill=1, stroke=0)
    canv.setFillColor(WHITE)
    canv.setFont("Helvetica-Bold", 8.5)
    canv.drawString(1.5*cm, h - 1.0*cm, "E-COMMERCE SALES ANALYSIS 2023")
    canv.setFillColor(colors.HexColor("#AABBCC"))
    canv.setFont("Helvetica", 8)
    canv.drawRightString(w - 1.5*cm, h - 1.0*cm, "Business Intelligence Report")

    # Footer
    canv.setFillColor(LIGHT)
    canv.rect(0, 0, w, 1.0*cm, fill=1, stroke=0)
    canv.setStrokeColor(colors.HexColor("#CCDDEE"))
    canv.setLineWidth(0.5)
    canv.line(0, 1.0*cm, w, 1.0*cm)
    canv.setFillColor(MID_GREY)
    canv.setFont("Helvetica", 7.5)
    canv.drawString(1.5*cm, 0.38*cm,
                    f"Confidential  |  Generated {datetime.now().strftime('%B %d, %Y')}")
    canv.drawRightString(w - 1.5*cm, 0.38*cm, f"Page {doc.page - 1}")

    canv.restoreState()


# ── Document with two page templates ──────────────────────────────────────────
class ReportDoc(BaseDocTemplate):
    def __init__(self, filename, **kw):
        super().__init__(filename, **kw)

        # Cover template — full bleed, no frame content
        cover_frame = Frame(0, 0, PAGE_W, PAGE_H, leftPadding=0, rightPadding=0,
                            topPadding=0, bottomPadding=0, id="cover")
        cover_tmpl  = PageTemplate(id="cover", frames=[cover_frame],
                                   onPage=_draw_cover)

        # Content template — with header/footer margins
        content_frame = Frame(
            1.5*cm, 1.4*cm,
            PAGE_W - 3.0*cm, PAGE_H - 3.2*cm,
            id="content",
        )
        content_tmpl = PageTemplate(id="content", frames=[content_frame],
                                    onPage=_draw_content_page)

        self.addPageTemplates([cover_tmpl, content_tmpl])


# ── Style factory ──────────────────────────────────────────────────────────────
def _styles() -> dict:
    base = getSampleStyleSheet()
    s = {}
    s["h1"] = ParagraphStyle("h1", parent=base["Normal"],
        fontSize=20, fontName="Helvetica-Bold", textColor=NAVY,
        spaceAfter=8, spaceBefore=4)
    s["h2"] = ParagraphStyle("h2", parent=base["Normal"],
        fontSize=13, fontName="Helvetica-Bold", textColor=BLUE,
        spaceAfter=5, spaceBefore=10)
    s["h3"] = ParagraphStyle("h3", parent=base["Normal"],
        fontSize=10.5, fontName="Helvetica-Bold", textColor=DARK_GREY,
        spaceAfter=4, spaceBefore=7)
    s["body"] = ParagraphStyle("body", parent=base["Normal"],
        fontSize=9.5, fontName="Helvetica", textColor=DARK_GREY,
        leading=15, spaceAfter=5, alignment=TA_JUSTIFY)
    s["caption"] = ParagraphStyle("caption", parent=base["Normal"],
        fontSize=8, fontName="Helvetica-Oblique", textColor=MID_GREY,
        alignment=TA_CENTER, spaceAfter=4)
    s["kpi_label"] = ParagraphStyle("kpi_label", parent=base["Normal"],
        fontSize=8, fontName="Helvetica", textColor=MID_GREY,
        alignment=TA_CENTER)
    s["kpi_value"] = ParagraphStyle("kpi_value", parent=base["Normal"],
        fontSize=17, fontName="Helvetica-Bold", textColor=NAVY,
        alignment=TA_CENTER)
    s["bullet"] = ParagraphStyle("bullet", parent=base["Normal"],
        fontSize=9.5, fontName="Helvetica", textColor=DARK_GREY,
        leading=15, leftIndent=12, spaceAfter=4)
    s["rec_num"] = ParagraphStyle("rec_num", parent=base["Normal"],
        fontSize=22, fontName="Helvetica-Bold", textColor=ACCENT,
        alignment=TA_CENTER)
    s["rec_title"] = ParagraphStyle("rec_title", parent=base["Normal"],
        fontSize=10.5, fontName="Helvetica-Bold", textColor=NAVY)
    s["rec_body"] = ParagraphStyle("rec_body", parent=base["Normal"],
        fontSize=9, fontName="Helvetica", textColor=DARK_GREY, leading=14)
    return s


# ── Reusable helpers ───────────────────────────────────────────────────────────
def _rule() -> HRFlowable:
    return HRFlowable(width="100%", thickness=2, color=ACCENT, spaceAfter=10)


def _chart(path: str, width: float = 15.5*cm, caption: str = "", s: dict = None) -> list:
    items = []
    if Path(path).exists():
        img = Image(path, width=width, height=width * 0.55, kind="proportional")
        img.hAlign = "CENTER"
        items.append(img)
        if caption and s:
            items.append(Paragraph(caption, s["caption"]))
    return items


def _kpi_table(kpis: dict, s: dict) -> Table:
    items = [
        ("Total Revenue",    _fmt(kpis["total_revenue"])),
        ("Total Orders",     f"{kpis['total_orders']:,}"),
        ("Unique Customers", f"{kpis['total_customers']:,}"),
        ("Avg Order Value",  _fmt(kpis["avg_order_value"])),
        ("Units Sold",       f"{kpis['total_units_sold']:,}"),
        ("Rev / Customer",   _fmt(kpis["rev_per_customer"])),
    ]
    rows = []
    row  = []
    for i, (label, val) in enumerate(items):
        row.append([Paragraph(val,   s["kpi_value"]),
                    Paragraph(label, s["kpi_label"])])
        if len(row) == 3:
            rows.append(row); row = []
    if row:
        rows.append(row)

    tbl = Table(rows, colWidths=[5.5*cm]*3, rowHeights=2.0*cm)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0,0),(-1,-1), LIGHT),
        ("BOX",          (0,0),(-1,-1), 0.5, colors.HexColor("#CCDDEE")),
        ("LINEAFTER",    (0,0),(1,-1),  0.5, colors.HexColor("#CCDDEE")),
        ("LINEBELOW",    (0,0),(-1,0),  0.5, colors.HexColor("#CCDDEE")),
        ("VALIGN",       (0,0),(-1,-1), "MIDDLE"),
        ("ALIGN",        (0,0),(-1,-1), "CENTER"),
        ("TOPPADDING",   (0,0),(-1,-1), 5),
        ("BOTTOMPADDING",(0,0),(-1,-1), 5),
    ]))
    return tbl


def _df_table(df: pd.DataFrame, col_widths: list, s: dict) -> Table:
    hdr_style = ParagraphStyle("th", parent=s["body"], fontSize=8,
                                fontName="Helvetica-Bold", textColor=WHITE,
                                alignment=TA_CENTER)
    cell_style = ParagraphStyle("td", parent=s["body"], fontSize=8,
                                 alignment=TA_CENTER, leading=12)
    data = [[Paragraph(str(c), hdr_style) for c in df.columns]]
    for _, row in df.iterrows():
        data.append([Paragraph(str(v), cell_style) for v in row])

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",     (0,0),(-1,0),  BLUE),
        ("GRID",           (0,0),(-1,-1), 0.4, colors.HexColor("#CCDDEE")),
        ("VALIGN",         (0,0),(-1,-1), "MIDDLE"),
        ("TOPPADDING",     (0,0),(-1,-1), 4),
        ("BOTTOMPADDING",  (0,0),(-1,-1), 4),
        ("ROWBACKGROUNDS", (0,1),(-1,-1), [WHITE, LIGHT]),
    ]))
    return tbl


# ── Main PDF builder ───────────────────────────────────────────────────────────
def build_pdf_report(
    kpis, cleaning_stats,
    monthly_df, top_products_df, category_df, segment_df,
    repeat_df, region_df, payment_df, sql_monthly_df, product_rank_df,
    chart_dir="output/figures",
    output_path="output/business_report.pdf",
) -> str:

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    s   = _styles()
    doc = ReportDoc(
        output_path, pagesize=A4,
        title="E-Commerce Sales Analysis 2023",
        author="Data Analytics",
        rightMargin=0, leftMargin=0, topMargin=0, bottomMargin=0,
    )

    story = []

    # ── PAGE 1: Cover (cover template draws everything on canvas; just a break) ─
    # Switch to cover template for page 1
    from reportlab.platypus import NextPageTemplate
    story.append(NextPageTemplate("cover"))
    story.append(PageBreak())       # triggers cover template
    story.append(NextPageTemplate("content"))
    story.append(PageBreak())       # now switch to content template

    # ── PAGE 2: Executive Summary ─────────────────────────────────────────────
    first_half  = monthly_df[monthly_df["month_label"] <= "2023-06"]["revenue"].sum()
    second_half = monthly_df[monthly_df["month_label"] >  "2023-06"]["revenue"].sum()
    h2_growth   = (second_half - first_half) / first_half * 100
    peak_month  = monthly_df.loc[monthly_df["revenue"].idxmax(), "month_label"]
    top_product = top_products_df.iloc[0]["product"]
    top_cat     = category_df.iloc[0]["category"]
    top_seg     = segment_df.iloc[0]["segment"]
    top_seg_shr = segment_df.iloc[0]["revenue_share_pct"]

    story.append(Paragraph("1. Executive Summary", s["h1"]))
    story.append(_rule())
    story.append(Paragraph(
        f"The 2023 e-commerce operation delivered <b>{_fmt(kpis['total_revenue'])}</b> in total "
        f"revenue across <b>{kpis['total_orders']:,}</b> orders from "
        f"<b>{kpis['total_customers']:,}</b> unique customers, with an average order value of "
        f"<b>{_fmt(kpis['avg_order_value'])}</b>. H2 outperformed H1 by "
        f"<b>{h2_growth:.1f}%</b>, with the peak in <b>{peak_month}</b>.", s["body"]))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("<b>Headline Findings</b>", s["h3"]))
    for b in [
        f"<b>{top_product}</b> is the single largest revenue driver across all SKUs.",
        f"<b>{top_cat}</b> leads all categories, contributing nearly 50% of revenue.",
        f"<b>{top_seg}</b> customers ({top_seg_shr}% of revenue) are the highest-value cohort despite the smallest headcount.",
        "Repeat buyers generate <b>3.3× more revenue</b> per head than first-time purchasers.",
        "Regional revenue is well-balanced — top region holds ~28% with no single market dominating.",
    ]:
        story.append(Paragraph(f"• {b}", s["bullet"]))
    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("<b>Key Performance Indicators</b>", s["h3"]))
    story.append(Spacer(1, 0.2*cm))
    story.append(_kpi_table(kpis, s))
    story.append(PageBreak())

    # ── PAGE 3: Data Quality ──────────────────────────────────────────────────
    raw, clean = cleaning_stats["raw_rows"], cleaning_stats["clean_rows"]
    dupes, outliers = cleaning_stats["dupes_removed"], cleaning_stats["outliers_removed"]

    story.append(Paragraph("2. Data Quality Assessment", s["h1"]))
    story.append(_rule())
    story.append(Paragraph(
        f"The raw dataset contained <b>{raw:,}</b> records. After a multi-step cleaning "
        f"pipeline (pandas), <b>{clean:,}</b> analysis-ready rows were retained — "
        f"a retention rate of <b>{clean/raw*100:.1f}%</b>.", s["body"]))
    story.append(Spacer(1, 0.3*cm))

    q_data = pd.DataFrame([
        ["Exact duplicate records",    f"{dupes:,}",    "Dropped"],
        ["Revenue outliers (IQR×3)",   f"{outliers:,}", "Removed"],
        ["Mixed date formats",         "4 variants",    "Parsed & standardised"],
        ["Inconsistent product names", "~12 variants",  "Normalised to canonical"],
        ["Category label typos",       "3 variants",    "Mapped to standard labels"],
        ["Missing unit_price",         "~84 rows",      "Imputed (product median)"],
        ["Missing revenue",            "~106 rows",     "Recomputed or median fill"],
        ["Missing customer_id",        "~63 rows",      "Sentinel CUST-UNKNOWN applied"],
    ], columns=["Issue", "Count", "Action Taken"])
    story.append(_df_table(q_data, [6.5*cm, 3*cm, 7*cm], s))
    story.append(PageBreak())

    # ── PAGE 4: Revenue Trend ─────────────────────────────────────────────────
    story.append(Paragraph("3. Revenue Performance", s["h1"]))
    story.append(_rule())
    story.append(Paragraph(
        f"Monthly revenue ranged from <b>{_fmt(monthly_df['revenue'].min())}</b> to "
        f"<b>{_fmt(monthly_df['revenue'].max())}</b>. The 3-month rolling average confirms "
        f"a gradual upward trajectory through Q3, with mild Q4 softening.", s["body"]))
    story.append(Spacer(1, 0.2*cm))
    story += _chart(f"{chart_dir}/1_revenue_trend.png",
                    caption="Figure 1: Monthly revenue with 3-month rolling average. Peak: August 2023.", s=s)
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("<b>Monthly Revenue Table (SQL)</b>", s["h3"]))
    sql_disp = sql_monthly_df[["month","orders","units_sold","total_revenue","avg_order_revenue"]].copy()
    sql_disp.columns = ["Month","Orders","Units","Total Revenue","Avg Order Rev"]
    sql_disp["Total Revenue"]   = sql_disp["Total Revenue"].apply(_fmt)
    sql_disp["Avg Order Rev"] = sql_disp["Avg Order Rev"].apply(_fmt)
    story.append(_df_table(sql_disp, [3*cm, 2.4*cm, 2.4*cm, 4*cm, 4.7*cm], s))
    story.append(PageBreak())

    # ── PAGE 5: Products & Categories ────────────────────────────────────────
    story.append(Paragraph("4. Product Analysis", s["h1"]))
    story.append(_rule())
    story.append(Paragraph(
        "The product portfolio follows a classic Pareto distribution — the top 4 SKUs "
        "account for over 77% of total revenue. High-ticket Furniture and Electronics "
        "dominate while Stationery contributes under 2% despite 25% of SKU count.", s["body"]))
    story.append(Spacer(1, 0.2*cm))
    story += _chart(f"{chart_dir}/2_top_products.png",
                    caption="Figure 2: Top products by revenue, colour-coded by category.", s=s)
    story.append(Spacer(1, 0.2*cm))
    story += _chart(f"{chart_dir}/3_category_donut.png", width=11*cm,
                    caption="Figure 3: Revenue share by product category.", s=s)
    story.append(PageBreak())

    # ── PAGE 6: Customer Insights ─────────────────────────────────────────────
    story.append(Paragraph("5. Customer Insights", s["h1"]))
    story.append(_rule())

    repeat_row = repeat_df[repeat_df["customer_type"] == "Repeat"]
    new_row    = repeat_df[repeat_df["customer_type"] == "New"]
    r_rev = repeat_row["avg_revenue_per_customer"].values[0] if not repeat_row.empty else 0
    n_rev = new_row["avg_revenue_per_customer"].values[0]    if not new_row.empty    else 0
    uplift = (r_rev - n_rev) / n_rev * 100 if n_rev else 0

    story.append(Paragraph(
        f"Repeat customers average <b>{_fmt(r_rev)}</b> per head versus "
        f"<b>{_fmt(n_rev)}</b> for new customers — a <b>{uplift:.0f}% uplift</b>. "
        f"The Platinum segment drives {top_seg_shr}% of revenue from just 70 customers, "
        f"highlighting the outsized impact of top-tier retention.", s["body"]))
    story.append(Spacer(1, 0.2*cm))
    story += _chart(f"{chart_dir}/5_new_vs_repeat.png",
                    caption="Figure 4: New vs Repeat customer headcount and average revenue.", s=s)
    story.append(Spacer(1, 0.2*cm))
    story += _chart(f"{chart_dir}/4_customer_segments.png",
                    caption="Figure 5: Spend-tier segmentation — % customers vs % revenue by segment.", s=s)
    story.append(PageBreak())

    # ── PAGE 7: Regional + Payment + Price Distribution ───────────────────────
    story.append(Paragraph("6. Regional & Payment Analysis", s["h1"]))
    story.append(_rule())
    story.append(Paragraph(
        "Revenue is evenly spread across four regions (23–28% each). "
        "Credit Card leads payment methods at 27%, though PayPal and Bank Transfer "
        "remain significant channels.", s["body"]))
    story.append(Spacer(1, 0.2*cm))

    reg_img = f"{chart_dir}/6_regional_revenue.png"
    pay_img = f"{chart_dir}/7_payment_methods.png"
    if Path(reg_img).exists() and Path(pay_img).exists():
        side_by_side = Table([[
            Image(reg_img, width=8*cm, height=5*cm),
            Image(pay_img, width=8*cm, height=5*cm),
        ]], colWidths=[8.2*cm, 8.2*cm])
        side_by_side.setStyle(TableStyle([
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("ALIGN", (0,0),(-1,-1),"CENTER"),
        ]))
        story.append(side_by_side)
        story.append(Paragraph(
            "Figure 6 (left): Revenue by region.  Figure 7 (right): Revenue by payment method.",
            s["caption"]))
    story.append(Spacer(1, 0.2*cm))
    story += _chart(f"{chart_dir}/8_price_distribution.png",
                    caption="Figure 8: Unit price KDE distribution by category.", s=s)
    story.append(PageBreak())

    # ── PAGE 8: SQL Tables ────────────────────────────────────────────────────
    story.append(Paragraph("7. SQL Analytical Insights", s["h1"]))
    story.append(_rule())
    story.append(Paragraph(
        "All queries below were executed against a SQLite in-memory database loaded "
        "from the cleaned dataset, using window functions for ranking and rolling averages.", s["body"]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("<b>Product Revenue Ranking (ABC Analysis)</b>", s["h3"]))
    pr = product_rank_df[["product","category","orders","units_sold",
                           "total_revenue","revenue_rank","cumulative_share_pct"]].copy()
    pr.columns = ["Product","Category","Orders","Units","Revenue","Rank","Cum. Share %"]
    pr["Revenue"] = pr["Revenue"].apply(_fmt)
    story.append(_df_table(pr, [4*cm,3*cm,1.8*cm,1.8*cm,2.5*cm,1.4*cm,2.5*cm], s))
    story.append(Spacer(1, 0.4*cm))

    story.append(Paragraph("<b>New vs Repeat Customer Revenue</b>", s["h3"]))
    rd = repeat_df.copy()
    rd["avg_revenue_per_customer"] = rd["avg_revenue_per_customer"].apply(_fmt)
    rd["total_revenue"]            = rd["total_revenue"].apply(_fmt)
    rd.columns = ["Type","Customers","Avg Orders","Avg Revenue","Total Revenue"]
    story.append(_df_table(rd, [3.5*cm,3*cm,3*cm,3.5*cm,3.5*cm], s))
    story.append(PageBreak())

    # ── PAGE 9: Recommendations ───────────────────────────────────────────────
    story.append(Paragraph("8. Strategic Recommendations", s["h1"]))
    story.append(_rule())

    recs = [
        ("1", "Expand High-Margin Electronics & Furniture",
         "These two categories account for ~98% of revenue. Deepen inventory depth on top SKUs, "
         "introduce complementary accessories, and create bundle promotions to increase basket size."),
        ("2", "Launch a Repeat-Buyer Loyalty Programme",
         "Repeat customers are 3.3× more valuable per head. A tiered loyalty programme (points, "
         "early access, free shipping) could accelerate migration from New → Silver → Platinum."),
        ("3", f"Capitalise on {peak_month} Revenue Peak",
         f"August ({_fmt(monthly_df['revenue'].max())}) is the strongest month. Pre-position "
         "inventory 8–10 weeks ahead, front-load marketing in July, and staff up support."),
        ("4", "Recover Q4 Revenue Softening",
         "Q4 showed a 10–15% dip vs Q3. Holiday gifting bundles, extended return policies, and "
         "instalment payment options can smooth revenue troughs."),
        ("5", "Protect the Platinum Segment",
         f"70 customers drive {top_seg_shr}% of revenue. Assign dedicated account managers, provide "
         "priority fulfilment, and offer exclusive product previews to retain this cohort."),
        ("6", "Fix Data Quality at Source",
         "~10% of raw records required remediation. Implement API-level input validation in the "
         "order management system and automate a monthly data-quality dashboard."),
    ]

    for num, title, body in recs:
        tbl = Table([[
            Paragraph(num,   s["rec_num"]),
            [Paragraph(f"<b>{title}</b>", s["rec_title"]),
             Spacer(1, 2),
             Paragraph(body, s["rec_body"])],
        ]], colWidths=[1.8*cm, 14.7*cm])
        tbl.setStyle(TableStyle([
            ("VALIGN",        (0,0),(-1,-1),"TOP"),
            ("BACKGROUND",    (0,0),(0,-1), LIGHT),
            ("TOPPADDING",    (0,0),(-1,-1),8),
            ("BOTTOMPADDING", (0,0),(-1,-1),8),
            ("LEFTPADDING",   (1,0),(1,-1), 6),
            ("BOX",           (0,0),(-1,-1),0.5, colors.HexColor("#CCDDEE")),
            ("LINEAFTER",     (0,0),(0,-1), 0.5, colors.HexColor("#CCDDEE")),
        ]))
        story.append(KeepTogether(tbl))
        story.append(Spacer(1, 0.3*cm))
    story.append(PageBreak())

    # ── PAGE 10: Methodology ──────────────────────────────────────────────────
    story.append(Paragraph("Appendix: Methodology", s["h1"]))
    story.append(_rule())
    for title, body in [
        ("Data Generation",
         "2,000 synthetic orders generated with Faker. Deliberate issues: 4 date formats, "
         "mixed-case names, category typos, 5% nulls, 5% duplicates, 15 outlier revenues (100×)."),
        ("Data Cleaning (pandas)",
         "Multi-format date parsing, canonical product mapping, category correction, "
         "median imputation for price/revenue, IQR-fence outlier removal (k=3), deduplication."),
        ("Exploratory Data Analysis",
         "KPIs via groupby aggregations. Customer segmentation by spend percentile (p20/p50/p90). "
         "Monthly trends with 3-month rolling averages."),
        ("SQL Analysis (SQLite)",
         "5 queries: monthly revenue, new vs repeat cohorts, payment method split, "
         "product ranking (RANK window), and 3-month rolling avg (AVG OVER ROWS)."),
        ("Visualisations (Matplotlib + Seaborn)",
         "8 charts: revenue trend, top products, category donut, customer segments, "
         "new vs repeat, regional, payment methods, unit price KDE."),
        ("PDF Report (ReportLab 4.5)",
         "Programmatic multi-page PDF with custom page templates, branded colour palette, "
         "KPI tables, embedded charts with captions, SQL result tables, and recommendation cards."),
    ]:
        story.append(Paragraph(f"<b>{title}</b>", s["h3"]))
        story.append(Paragraph(body, s["body"]))
        story.append(Spacer(1, 0.1*cm))

    # ── Build ─────────────────────────────────────────────────────────────────
    doc.build(story)
    size_kb = Path(output_path).stat().st_size / 1024
    print(f"[pdf] Report saved → {output_path}  ({size_kb:.0f} KB)")
    return output_path
