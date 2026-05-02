"""
data_cleaning.py
----------------
Cleans the raw e-commerce dataset using pandas best-practices:

  1. Parse and standardise order_date (handles multiple date formats)
  2. Strip/normalise text columns (product, category)
  3. Impute missing numeric values (unit_price, revenue)
  4. Drop true duplicates; flag near-duplicates kept for audit
  5. Remove statistical outliers in revenue (IQR fence)
  6. Validate and cast data types
"""

import pandas as pd
import numpy as np
from pathlib import Path


# ── Known canonical product → category mapping (ground truth) ─────────────────

PRODUCT_CATEGORY_MAP = {
    "laptop pro":          "Electronics",
    "wireless mouse":      "Electronics",
    "usb-c hub":           "Electronics",
    "webcam hd":           "Electronics",
    "monitor 27in":        "Electronics",
    "headset pro":         "Electronics",
    "office chair":        "Furniture",
    "standing desk":       "Furniture",
    "desk lamp":           "Furniture",
    "notebook set":        "Stationery",
    "ballpoint pens 10pk": "Stationery",
    "planner 2024":        "Stationery",
}

# Canonical product names (title-cased)
CANONICAL_PRODUCTS = {k: k.replace("-", "-").title() for k in PRODUCT_CATEGORY_MAP}
CANONICAL_PRODUCTS["usb-c hub"] = "USB-C Hub"
CANONICAL_PRODUCTS["webcam hd"] = "Webcam HD"
CANONICAL_PRODUCTS["monitor 27in"] = "Monitor 27in"


def _parse_dates(series: pd.Series) -> pd.Series:
    """
    Try multiple date formats in order; fall back to pd.NaT on failure.
    This handles the mixed-format mess introduced during data entry.
    """
    formats = ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%B %d, %Y"]
    parsed  = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    remaining = series.copy()
    for fmt in formats:
        mask     = parsed.isna() & remaining.notna()
        if not mask.any():
            break
        attempt  = pd.to_datetime(remaining[mask], format=fmt, errors="coerce")
        parsed.update(attempt.dropna())

    return parsed


def _normalise_product(series: pd.Series) -> pd.Series:
    """Strip whitespace, lowercase, map underscores, canonicalize name."""
    cleaned = (
        series
        .str.strip()
        .str.replace("_", " ", regex=False)
        .str.lower()
    )
    canonical = cleaned.map(lambda x: CANONICAL_PRODUCTS.get(x, x.title()) if pd.notna(x) else np.nan)
    return canonical


def _normalise_category(series: pd.Series, product_series: pd.Series) -> pd.Series:
    """
    Standardise category labels.
    Where category is missing or garbled, backfill from the product lookup.
    """
    # Strip and title-case
    cat = series.str.strip().str.title()

    # Fix known typos
    typo_map = {
        "Electrnics":  "Electronics",
        "Furnitur":    "Furniture",
        "Stationary":  "Stationery",   # common misspelling
    }
    cat = cat.replace(typo_map)

    # Backfill from product lookup where category is null / unknown
    product_lower = product_series.str.lower().str.replace("_", " ", regex=False).str.strip()
    inferred      = product_lower.map(PRODUCT_CATEGORY_MAP)
    cat           = cat.where(cat.isin(["Electronics", "Furniture", "Stationery"]), inferred)

    return cat


def _remove_outliers_iqr(df: pd.DataFrame, col: str, multiplier: float = 3.0) -> pd.DataFrame:
    """
    Remove rows where col falls outside [Q1 - k*IQR, Q3 + k*IQR].
    Using k=3 (Tukey's extreme-outlier fence) to avoid discarding legitimate
    high-value orders while catching data-entry errors.
    """
    q1, q3 = df[col].quantile([0.25, 0.75])
    iqr     = q3 - q1
    lo, hi  = q1 - multiplier * iqr, q3 + multiplier * iqr
    n_before = len(df)
    df       = df[(df[col] >= lo) & (df[col] <= hi)]
    n_removed = n_before - len(df)
    if n_removed:
        print(f"[cleaning] Outlier removal ({col}): dropped {n_removed:,} rows "
              f"(fence [{lo:.2f}, {hi:.2f}])")
    return df


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """
    Full cleaning pipeline.  Returns a tidy DataFrame ready for analysis.

    Parameters
    ----------
    df : raw DataFrame (as loaded from CSV)

    Returns
    -------
    Cleaned pd.DataFrame
    """
    print(f"[cleaning] Input shape: {df.shape}")

    # ── Step 1: Drop fully-empty rows ─────────────────────────────────────────
    df = df.dropna(how="all")

    # ── Step 2: Remove exact duplicates ───────────────────────────────────────
    n_before = len(df)
    df       = df.drop_duplicates()
    print(f"[cleaning] Exact duplicates removed: {n_before - len(df):,}")

    # ── Step 3: Parse order_date ───────────────────────────────────────────────
    df["order_date"] = _parse_dates(df["order_date"].astype(str))
    n_bad_dates = df["order_date"].isna().sum()
    if n_bad_dates:
        print(f"[cleaning] Unparseable dates dropped: {n_bad_dates}")
    df = df.dropna(subset=["order_date"])
    df["year"]  = df["order_date"].dt.year
    df["month"] = df["order_date"].dt.month
    df["month_label"] = df["order_date"].dt.to_period("M").astype(str)

    # ── Step 4: Normalise product names ────────────────────────────────────────
    df["product"] = _normalise_product(df["product"])

    # ── Step 5: Normalise / impute category ────────────────────────────────────
    df["category"] = _normalise_category(df["category"], df["product"])

    # ── Step 6: Cast numeric columns ──────────────────────────────────────────
    df["quantity"]   = pd.to_numeric(df["quantity"],   errors="coerce").astype("Int64")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["revenue"]    = pd.to_numeric(df["revenue"],    errors="coerce")

    # ── Step 7: Impute missing unit_price (median by product) ─────────────────
    median_price = df.groupby("product")["unit_price"].transform("median")
    df["unit_price"] = df["unit_price"].fillna(median_price)

    # ── Step 8: Impute / recompute missing revenue ────────────────────────────
    # Prefer quantity × unit_price; fall back to global median
    computable = df["quantity"].notna() & df["unit_price"].notna()
    df.loc[df["revenue"].isna() & computable, "revenue"] = (
        df["quantity"] * df["unit_price"]
    )
    global_median_revenue = df["revenue"].median()
    df["revenue"] = df["revenue"].fillna(global_median_revenue)
    df["revenue"] = df["revenue"].round(2)

    # ── Step 9: Impute missing customer_id with a sentinel ────────────────────
    df["customer_id"] = df["customer_id"].fillna("CUST-UNKNOWN")

    # ── Step 10: Remove revenue outliers (data-entry errors) ──────────────────
    df = _remove_outliers_iqr(df, "revenue", multiplier=3.0)

    # ── Step 11: Final type cleanup ────────────────────────────────────────────
    df["quantity"] = df["quantity"].astype(int)
    df = df.reset_index(drop=True)

    print(f"[cleaning] Output shape: {df.shape}")
    print(f"[cleaning] Remaining nulls:\n{df.isnull().sum()[df.isnull().sum() > 0]}")
    return df


def load_and_clean(csv_path: str, output_path: str | None = None) -> pd.DataFrame:
    """Convenience wrapper: load CSV → clean → optionally save."""
    df  = pd.read_csv(csv_path)
    df  = clean_dataset(df)
    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
        print(f"[cleaning] Cleaned data saved → {output_path}")
    return df
