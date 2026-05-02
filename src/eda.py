"""
eda.py
------
Exploratory Data Analysis module.

Computes and returns structured summary statistics for:
  - Overall business KPIs
  - Revenue trends over time (monthly)
  - Top-selling products (by revenue and by units)
  - Customer segmentation (spend bands)
  - Category performance breakdown
"""

import pandas as pd
import numpy as np


def compute_kpis(df: pd.DataFrame) -> dict:
    """
    High-level business KPIs derived from the cleaned dataset.

    Returns a dict of scalar metrics used in the final report.
    """
    total_revenue    = df["revenue"].sum()
    total_orders     = df["order_id"].nunique()
    total_customers  = df[df["customer_id"] != "CUST-UNKNOWN"]["customer_id"].nunique()
    avg_order_value  = df.groupby("order_id")["revenue"].sum().mean()
    total_units_sold = df["quantity"].sum()

    # Revenue per customer (among identified customers)
    rev_per_customer = (
        df[df["customer_id"] != "CUST-UNKNOWN"]
        .groupby("customer_id")["revenue"]
        .sum()
        .mean()
    )

    kpis = {
        "total_revenue":    round(total_revenue, 2),
        "total_orders":     total_orders,
        "total_customers":  total_customers,
        "avg_order_value":  round(avg_order_value, 2),
        "total_units_sold": int(total_units_sold),
        "rev_per_customer": round(rev_per_customer, 2),
        "date_range_start": df["order_date"].min().strftime("%Y-%m-%d"),
        "date_range_end":   df["order_date"].max().strftime("%Y-%m-%d"),
    }
    return kpis


def monthly_revenue_trend(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate revenue and order count by calendar month.

    Returns a DataFrame indexed by month_label with columns:
      revenue, orders, avg_order_value, mom_growth_pct
    """
    monthly = (
        df.groupby("month_label")
        .agg(
            revenue=("revenue",  "sum"),
            orders =("order_id", "nunique"),
            units  =("quantity", "sum"),
        )
        .sort_index()
        .reset_index()
    )

    monthly["avg_order_value"] = (monthly["revenue"] / monthly["orders"]).round(2)

    # Month-over-month revenue growth (%)
    monthly["mom_growth_pct"] = (
        monthly["revenue"].pct_change() * 100
    ).round(2)

    # 3-month rolling average (smoothed trend)
    monthly["revenue_rolling_3m"] = (
        monthly["revenue"].rolling(3, min_periods=1).mean().round(2)
    )

    return monthly


def top_products(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """
    Rank products by total revenue and total units sold.

    Returns a DataFrame with columns:
      product, category, total_revenue, total_units, orders, avg_unit_price, revenue_share_pct
    """
    prod = (
        df.groupby(["product", "category"])
        .agg(
            total_revenue =("revenue",    "sum"),
            total_units   =("quantity",   "sum"),
            orders        =("order_id",   "nunique"),
            avg_unit_price=("unit_price", "mean"),
        )
        .reset_index()
        .sort_values("total_revenue", ascending=False)
    )

    total_rev = prod["total_revenue"].sum()
    prod["revenue_share_pct"] = (prod["total_revenue"] / total_rev * 100).round(2)
    prod["avg_unit_price"]    = prod["avg_unit_price"].round(2)
    prod["total_revenue"]     = prod["total_revenue"].round(2)

    return prod.head(top_n)


def category_performance(df: pd.DataFrame) -> pd.DataFrame:
    """
    Revenue and unit breakdown per product category.
    """
    cat = (
        df.groupby("category")
        .agg(
            total_revenue=("revenue",  "sum"),
            total_units  =("quantity", "sum"),
            orders       =("order_id", "nunique"),
            products     =("product",  "nunique"),
        )
        .reset_index()
        .sort_values("total_revenue", ascending=False)
    )

    total_rev = cat["total_revenue"].sum()
    cat["revenue_share_pct"] = (cat["total_revenue"] / total_rev * 100).round(2)
    cat["total_revenue"]     = cat["total_revenue"].round(2)
    return cat


def customer_segmentation(df: pd.DataFrame) -> pd.DataFrame:
    """
    Segment customers into spend tiers: Bronze / Silver / Gold / Platinum.

    Segmentation thresholds (percentile-based):
      Platinum : top 10 %  of total spend
      Gold     : 50–90 %
      Silver   : 20–50 %
      Bronze   : bottom 20 %

    Returns a summary DataFrame with segment name, customer count,
    avg spend, and revenue contribution.
    """
    # Exclude sentinel unknown customers
    known = df[df["customer_id"] != "CUST-UNKNOWN"]
    cust_spend = known.groupby("customer_id")["revenue"].sum().reset_index()
    cust_spend.columns = ["customer_id", "total_spend"]

    p20, p50, p90 = cust_spend["total_spend"].quantile([0.20, 0.50, 0.90])

    def assign_segment(spend: float) -> str:
        if   spend >= p90: return "Platinum"
        elif spend >= p50: return "Gold"
        elif spend >= p20: return "Silver"
        else:              return "Bronze"

    cust_spend["segment"] = cust_spend["total_spend"].apply(assign_segment)

    summary = (
        cust_spend.groupby("segment")
        .agg(
            customers  =("customer_id", "count"),
            avg_spend  =("total_spend", "mean"),
            total_spend=("total_spend", "sum"),
        )
        .reset_index()
    )

    total_spend = summary["total_spend"].sum()
    summary["revenue_share_pct"] = (summary["total_spend"] / total_spend * 100).round(2)
    summary["avg_spend"]         = summary["avg_spend"].round(2)
    summary["total_spend"]       = summary["total_spend"].round(2)

    # Natural segment order
    order = ["Platinum", "Gold", "Silver", "Bronze"]
    summary["segment"] = pd.Categorical(summary["segment"], categories=order, ordered=True)
    return summary.sort_values("segment").reset_index(drop=True)


def regional_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Revenue breakdown by sales region."""
    reg = (
        df[df["region"].notna()]
        .groupby("region")
        .agg(
            total_revenue=("revenue",  "sum"),
            orders       =("order_id", "nunique"),
        )
        .reset_index()
        .sort_values("total_revenue", ascending=False)
    )
    total = reg["total_revenue"].sum()
    reg["revenue_share_pct"] = (reg["total_revenue"] / total * 100).round(2)
    reg["total_revenue"]     = reg["total_revenue"].round(2)
    return reg
