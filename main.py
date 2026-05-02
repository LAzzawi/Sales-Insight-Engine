"""
main.py
-------
Orchestrates the complete e-commerce sales analysis pipeline:

  Stage 1 → Generate raw messy dataset (CSV)
  Stage 2 → Clean and standardise the data
  Stage 3 → Exploratory Data Analysis (KPIs + aggregations)
  Stage 4 → SQL analytical queries (SQLite in-memory)
  Stage 5 → Generate visualisations
  Stage 6 → Write final business report

Run from the project root:
    python main.py
"""

import sys
import time
from pathlib import Path

# Allow imports from src/ without installing the package
sys.path.insert(0, str(Path(__file__).parent))

from src.data_generator import generate_raw_dataset
from src.data_cleaning   import load_and_clean
from src.eda             import (
    compute_kpis,
    monthly_revenue_trend,
    top_products,
    category_performance,
    customer_segmentation,
    regional_breakdown,
)
from src.sql_analysis    import load_into_sqlite, run_all_queries
from src.visualizations  import generate_all_charts
from src.report          import generate_report
from src.pdf_report      import build_pdf_report

# ── Path constants ─────────────────────────────────────────────────────────────

RAW_DATA_PATH     = "data/raw_sales_data.csv"
CLEAN_DATA_PATH   = "output/cleaned_data.csv"
FIGURES_DIR       = "output/figures"
REPORT_PATH       = "output/business_report.txt"
PDF_PATH          = "output/business_report.pdf"


def banner(title: str) -> None:
    pad = "─" * 60
    print(f"\n{pad}\n  {title}\n{pad}")


def main() -> None:
    start_time = time.time()

    # ─────────────────────────────────────────────────────────────────────────
    # STAGE 1: Generate raw messy dataset
    # ─────────────────────────────────────────────────────────────────────────
    banner("STAGE 1 — Generating Raw Dataset")
    raw_df = generate_raw_dataset(n_orders=2000, output_path=RAW_DATA_PATH)
    print(f"  Raw shape   : {raw_df.shape}")
    print(f"  Null counts : \n{raw_df.isnull().sum().to_string()}")
    print(f"  Sample rows :\n{raw_df.head(3).to_string()}")

    raw_rows = len(raw_df)

    # ─────────────────────────────────────────────────────────────────────────
    # STAGE 2: Clean the data
    # ─────────────────────────────────────────────────────────────────────────
    banner("STAGE 2 — Cleaning Data")
    clean_df = load_and_clean(RAW_DATA_PATH, output_path=CLEAN_DATA_PATH)

    # Compute stats for the report
    cleaning_stats = {
        "raw_rows":         raw_rows,
        "clean_rows":       len(clean_df),
        "dupes_removed":    raw_rows - len(raw_df.drop_duplicates()),
        "outliers_removed": raw_rows - len(raw_df.drop_duplicates()) - len(clean_df)
                            + (raw_rows - len(raw_df.drop_duplicates())),
    }
    # Simpler: just capture before/after row counts; outlier count from diff
    dupes          = raw_rows - len(raw_df.drop_duplicates())
    cleaning_stats = {
        "raw_rows":         raw_rows,
        "clean_rows":       len(clean_df),
        "dupes_removed":    dupes,
        "outliers_removed": max(0, raw_rows - dupes - len(clean_df)),
    }

    # ─────────────────────────────────────────────────────────────────────────
    # STAGE 3: Exploratory Data Analysis
    # ─────────────────────────────────────────────────────────────────────────
    banner("STAGE 3 — Exploratory Data Analysis")

    kpis       = compute_kpis(clean_df)
    monthly_df = monthly_revenue_trend(clean_df)
    top_prod   = top_products(clean_df, top_n=10)
    cat_df     = category_performance(clean_df)
    seg_df     = customer_segmentation(clean_df)
    region_df  = regional_breakdown(clean_df)

    print("\n  ── KPIs ──────────────────────────────")
    for k, v in kpis.items():
        print(f"  {k:<22}: {v}")

    print("\n  ── Monthly Revenue (first 6 months) ──")
    print(monthly_df.head(6).to_string(index=False))

    print("\n  ── Top 5 Products by Revenue ─────────")
    print(top_prod[["product","category","total_revenue","revenue_share_pct"]].head(5).to_string(index=False))

    print("\n  ── Category Performance ──────────────")
    print(cat_df.to_string(index=False))

    print("\n  ── Customer Segments ─────────────────")
    print(seg_df.to_string(index=False))

    print("\n  ── Regional Breakdown ────────────────")
    print(region_df.to_string(index=False))

    # ─────────────────────────────────────────────────────────────────────────
    # STAGE 4: SQL Analytical Queries (SQLite)
    # ─────────────────────────────────────────────────────────────────────────
    banner("STAGE 4 — SQL Analysis (SQLite)")
    conn        = load_into_sqlite(clean_df)
    sql_results = run_all_queries(conn)
    repeat_df   = sql_results["new_vs_repeat_customers"]
    payment_df  = sql_results["payment_method_revenue"]
    conn.close()

    # ─────────────────────────────────────────────────────────────────────────
    # STAGE 5: Visualisations
    # ─────────────────────────────────────────────────────────────────────────
    banner("STAGE 5 — Generating Visualisations")
    chart_paths = generate_all_charts(
        df          = clean_df,
        monthly_df  = monthly_df,
        top_prod_df = top_prod,
        category_df = cat_df,
        segment_df  = seg_df,
        repeat_df   = repeat_df,
        region_df   = region_df,
        payment_df  = payment_df,
        output_dir  = FIGURES_DIR,
    )

    # ─────────────────────────────────────────────────────────────────────────
    # STAGE 6: Business Report
    # ─────────────────────────────────────────────────────────────────────────
    banner("STAGE 6 — Generating Business Report")
    report_text = generate_report(
        kpis            = kpis,
        cleaning_stats  = cleaning_stats,
        monthly_df      = monthly_df,
        top_products_df = top_prod,
        category_df     = cat_df,
        segment_df      = seg_df,
        repeat_df       = repeat_df,
        region_df       = region_df,
        payment_df      = payment_df,
        chart_paths     = chart_paths,
        output_path     = REPORT_PATH,
    )

    # ─────────────────────────────────────────────────────────────────────────
    # STAGE 7: PDF Report
    # ─────────────────────────────────────────────────────────────────────────
    banner("STAGE 7 — Generating PDF Report")

    # Re-open SQLite to pull the extra tables needed by the PDF builder
    conn2           = load_into_sqlite(clean_df)
    sql_results2    = run_all_queries(conn2)
    sql_monthly     = sql_results2["monthly_revenue"]
    product_rank    = sql_results2["product_ranking"]
    conn2.close()

    build_pdf_report(
        kpis            = kpis,
        cleaning_stats  = cleaning_stats,
        monthly_df      = monthly_df,
        top_products_df = top_prod,
        category_df     = cat_df,
        segment_df      = seg_df,
        repeat_df       = repeat_df,
        region_df       = region_df,
        payment_df      = payment_df,
        sql_monthly_df  = sql_monthly,
        product_rank_df = product_rank,
        chart_dir       = FIGURES_DIR,
        output_path     = PDF_PATH,
    )

    # ─────────────────────────────────────────────────────────────────────────
    # Summary
    # ─────────────────────────────────────────────────────────────────────────
    elapsed = time.time() - start_time
    banner(f"PIPELINE COMPLETE  ({elapsed:.1f}s)")
    print(f"  Raw dataset        → {RAW_DATA_PATH}")
    print(f"  Cleaned dataset    → {CLEAN_DATA_PATH}")
    print(f"  Charts ({len(chart_paths)})          → {FIGURES_DIR}/")
    print(f"  Business report    → {REPORT_PATH}")
    print(f"  PDF report         → {PDF_PATH}")
    print()
    print("  ── Report Preview (first 40 lines) ──────────────────────────")
    for line in report_text.splitlines()[:40]:
        print(f"  {line}")


if __name__ == "__main__":
    main()
