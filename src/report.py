"""
report.py
---------
Assembles a structured plain-text business report from all analysis outputs.

The report covers:
  • Executive Summary
  • Data Quality Assessment
  • Revenue Performance
  • Product Analysis
  • Customer Insights
  • Regional & Payment Analysis
  • Strategic Recommendations
"""

from pathlib import Path
import pandas as pd


def _divider(char: str = "─", width: int = 72) -> str:
    return char * width


def _section(title: str) -> str:
    return f"\n{_divider('═')}\n  {title.upper()}\n{_divider('═')}\n"


def _fmt(val: float) -> str:
    """Format a currency value to a human-readable string."""
    if val >= 1_000_000:
        return f"${val/1_000_000:.2f}M"
    elif val >= 1_000:
        return f"${val/1_000:.1f}K"
    return f"${val:,.2f}"


def generate_report(
    kpis:            dict,
    cleaning_stats:  dict,
    monthly_df:      pd.DataFrame,
    top_products_df: pd.DataFrame,
    category_df:     pd.DataFrame,
    segment_df:      pd.DataFrame,
    repeat_df:       pd.DataFrame,
    region_df:       pd.DataFrame,
    payment_df:      pd.DataFrame,
    chart_paths:     dict,
    output_path:     str = "output/business_report.txt",
) -> str:
    """
    Build the full business report as a string and write it to output_path.

    Parameters
    ----------
    kpis            : dict from eda.compute_kpis()
    cleaning_stats  : dict with keys raw_rows, clean_rows, dupes_removed, outliers_removed
    monthly_df      : from eda.monthly_revenue_trend()
    top_products_df : from eda.top_products()
    category_df     : from eda.category_performance()
    segment_df      : from eda.customer_segmentation()
    repeat_df       : from sql_analysis.new_vs_repeat_customers()
    region_df       : from eda.regional_breakdown()
    payment_df      : from sql_analysis.revenue_by_payment_method()
    chart_paths     : dict of chart name → file path
    output_path     : where to write the .txt report

    Returns
    -------
    The full report as a string.
    """
    lines = []
    a = lines.append  # shorthand

    # ── Header ────────────────────────────────────────────────────────────────
    a(_divider("═"))
    a("  E-COMMERCE SALES ANALYSIS — BUSINESS REPORT 2023")
    a(_divider("═"))
    a(f"  Period Covered : {kpis['date_range_start']} → {kpis['date_range_end']}")
    a(f"  Report Generated : via Python automated pipeline")
    a(_divider())

    # ── 1. Executive Summary ──────────────────────────────────────────────────
    a(_section("1. Executive Summary"))

    # Determine revenue trend direction
    first_half_rev  = monthly_df[monthly_df["month_label"] <= "2023-06"]["revenue"].sum()
    second_half_rev = monthly_df[monthly_df["month_label"] >  "2023-06"]["revenue"].sum()
    trend_direction = "upward" if second_half_rev > first_half_rev else "downward"
    growth_pct      = (second_half_rev - first_half_rev) / first_half_rev * 100

    peak_month = monthly_df.loc[monthly_df["revenue"].idxmax(), "month_label"]
    top_product = top_products_df.iloc[0]["product"]
    top_category = category_df.iloc[0]["category"]
    top_segment  = segment_df.iloc[0]["segment"]
    top_seg_rev_share = segment_df.iloc[0]["revenue_share_pct"]

    a(f"""The 2023 e-commerce operation generated {_fmt(kpis['total_revenue'])} in total
revenue across {kpis['total_orders']:,} orders from {kpis['total_customers']:,} unique
customers. Average order value stood at {_fmt(kpis['avg_order_value'])}.

Revenue followed a {trend_direction} trend through the year, with H2 {'outperforming' if trend_direction == 'upward' else 'underperforming'} H1 by {abs(growth_pct):.1f}%. The strongest month was {peak_month}.

Key finding: '{top_product}' is the top revenue driver; {top_category} leads all
categories; and {top_segment} customers account for {top_seg_rev_share}% of revenue
despite being the smallest segment by headcount.\
""")

    # ── 2. Data Quality Assessment ────────────────────────────────────────────
    a(_section("2. Data Quality Assessment"))
    raw   = cleaning_stats["raw_rows"]
    clean = cleaning_stats["clean_rows"]
    dupes = cleaning_stats["dupes_removed"]
    outliers = cleaning_stats["outliers_removed"]
    a(f"""  Raw rows ingested         : {raw:,}
  Exact duplicates removed  : {dupes:,}  ({dupes/raw*100:.1f}% of raw data)
  Outliers removed (IQR×3)  : {outliers:,}
  Final clean rows          : {clean:,}  ({clean/raw*100:.1f}% of raw data retained)

  Issues handled:
  ✓ Mixed date formats (4 variants)   → standardised to YYYY-MM-DD
  ✓ Mixed-case / whitespace products  → normalised to canonical names
  ✓ Category typos / inconsistencies  → mapped to standard labels
  ✓ Missing unit_price                → imputed from product median
  ✓ Missing revenue                   → recomputed qty × unit_price or median
  ✓ Missing customer_id               → sentinel 'CUST-UNKNOWN' applied
  ✓ Revenue outliers (×100 entries)   → removed via IQR fence\
""")

    # ── 3. Revenue Performance ────────────────────────────────────────────────
    a(_section("3. Revenue Performance"))
    best_month  = monthly_df.loc[monthly_df["revenue"].idxmax()]
    worst_month = monthly_df.loc[monthly_df["revenue"].idxmin()]
    avg_mom_growth = monthly_df["mom_growth_pct"].dropna().mean()

    a(f"""  Total Revenue        : {_fmt(kpis['total_revenue'])}
  Total Units Sold     : {kpis['total_units_sold']:,}
  Avg Order Value      : {_fmt(kpis['avg_order_value'])}
  Avg Rev / Customer   : {_fmt(kpis['rev_per_customer'])}

  Monthly breakdown:
  ├── Peak month   : {best_month['month_label']}  ({_fmt(best_month['revenue'])})
  ├── Worst month  : {worst_month['month_label']}  ({_fmt(worst_month['revenue'])})
  └── Avg MoM growth: {avg_mom_growth:+.1f}%

  Chart: {chart_paths['revenue_trend']}\
""")

    # ── 4. Product Analysis ───────────────────────────────────────────────────
    a(_section("4. Product Analysis — Top 5 by Revenue"))
    for _, row in top_products_df.head(5).iterrows():
        a(f"  #{int(row.name)+1 if hasattr(row,'name') else ''} {row['product']:<28} "
          f"Revenue: {_fmt(row['total_revenue'])}  "
          f"({row['revenue_share_pct']:.1f}% share)  "
          f"Units: {int(row['total_units']):,}")

    a(f"\n  Chart: {chart_paths['top_products']}")

    # Category breakdown
    a(f"\n  Category Performance:")
    for _, row in category_df.iterrows():
        a(f"  ├── {row['category']:<14} {_fmt(row['total_revenue'])}  "
          f"({row['revenue_share_pct']:.1f}%)  "
          f"{row['orders']:,} orders  {row['products']} products")
    a(f"\n  Chart: {chart_paths['category_donut']}")

    # ── 5. Customer Insights ──────────────────────────────────────────────────
    a(_section("5. Customer Insights"))

    # Repeat vs new
    repeat_row = repeat_df[repeat_df["customer_type"] == "Repeat"]
    new_row    = repeat_df[repeat_df["customer_type"] == "New"]
    if not repeat_row.empty and not new_row.empty:
        r_rev  = repeat_row["avg_revenue_per_customer"].values[0]
        n_rev  = new_row  ["avg_revenue_per_customer"].values[0]
        uplift = (r_rev - n_rev) / n_rev * 100 if n_rev else 0
        a(f"""  Repeat vs New Customers:
  ├── Repeat buyers generate {_fmt(r_rev)} avg revenue vs {_fmt(n_rev)} for new
  └── Repeat buyers are {uplift:.0f}% more valuable per customer on average
""")

    a("  Customer Segments (spend-based):")
    for _, row in segment_df.iterrows():
        a(f"  ├── {row['segment']:<9}  {row['customers']:>5,} customers  "
          f"Avg spend: {_fmt(row['avg_spend'])}  "
          f"Revenue share: {row['revenue_share_pct']:.1f}%")
    a(f"\n  Chart: {chart_paths['customer_segments']}")
    a(f"  Chart: {chart_paths['new_vs_repeat']}")

    # ── 6. Regional & Payment Analysis ───────────────────────────────────────
    a(_section("6. Regional & Payment Analysis"))
    a("  Revenue by Region:")
    for _, row in region_df.iterrows():
        a(f"  ├── {row['region']:<8} {_fmt(row['total_revenue'])}  ({row['revenue_share_pct']:.1f}%)")
    a(f"\n  Chart: {chart_paths['regional_revenue']}")

    a("\n  Revenue by Payment Method:")
    for _, row in payment_df.iterrows():
        a(f"  ├── {row['payment_method']:<18} {_fmt(row['total_revenue'])}  "
          f"({row['revenue_share_pct']:.1f}%)")
    a(f"\n  Chart: {chart_paths['payment_methods']}")

    # ── 7. Strategic Recommendations ──────────────────────────────────────────
    a(_section("7. Strategic Recommendations"))
    a(f"""  Based on the 2023 data analysis, the following actions are recommended:

  1. DOUBLE DOWN ON ELECTRONICS
     Electronics drives the majority of revenue. Expand the product line,
     prioritise stock depth on top SKUs (Laptop Pro, Monitor 27in), and
     consider bundle promotions with accessories.

  2. INVEST IN REPEAT CUSTOMER RETENTION
     Repeat buyers are significantly more valuable. Introduce a loyalty
     programme or subscription model to increase purchase frequency.
     Target Silver/Bronze customers for upsell campaigns.

  3. MAXIMISE PEAK MONTH OPPORTUNITY
     Revenue spikes sharply in {peak_month}. Plan inventory, marketing
     spend, and staffing well in advance to capture full demand.

  4. ADDRESS OFF-PEAK SLUMPS
     {worst_month['month_label']} is the weakest month. Consider flash
     promotions, email win-back campaigns, or seasonal product launches
     to smooth revenue troughs.

  5. LEVERAGE PLATINUM CUSTOMER SEGMENT
     Platinum customers ({top_seg_rev_share}% of revenue, small headcount) are the
     highest-value cohort. Offer VIP service tiers, early access to new
     products, and dedicated account support to protect this revenue base.

  6. OPTIMISE REGIONAL STRATEGY
     The leading region outperforms others — investigate whether this is
     driven by demographics, logistics, or marketing spend. Replicate
     winning strategies in underperforming regions.

  7. DATA QUALITY PROGRAMME
     ~5% of records had missing or garbled values, and 5% were duplicates.
     Implement input validation at the point-of-sale and order management
     system to reduce data cleaning overhead in future cycles.\
""")

    # ── Footer ────────────────────────────────────────────────────────────────
    a(f"\n{_divider()}")
    a("  END OF REPORT")
    a(f"  Charts generated in: output/figures/")
    a(_divider("═"))

    report_text = "\n".join(lines)

    # Write to file
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    print(f"[report] Business report written → {output_path}")
    return report_text
