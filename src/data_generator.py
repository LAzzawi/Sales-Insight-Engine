"""
data_generator.py
-----------------
Generates a realistic but intentionally messy e-commerce sales dataset.

Messiness introduced:
  - Missing values across key columns
  - Duplicate order rows
  - Inconsistent date formats
  - Mixed-case / whitespace product names
  - Inconsistent category labels
  - Outlier / erroneous revenue values
"""

import random
import pandas as pd
import numpy as np
from faker import Faker
from pathlib import Path

fake = Faker()
Faker.seed(42)
random.seed(42)
np.random.seed(42)

# ── Business constants ────────────────────────────────────────────────────────

PRODUCTS = {
    "Laptop Pro":          ("Electronics",  800, 1500),
    "Wireless Mouse":      ("Electronics",   15,   45),
    "USB-C Hub":           ("Electronics",   25,   80),
    "Office Chair":        ("Furniture",    150,  600),
    "Standing Desk":       ("Furniture",    300,  900),
    "Notebook Set":        ("Stationery",     5,   20),
    "Ballpoint Pens 10pk": ("Stationery",     3,   12),
    "Webcam HD":           ("Electronics",   40,  150),
    "Monitor 27in":        ("Electronics",  200,  500),
    "Desk Lamp":           ("Furniture",     20,   80),
    "Headset Pro":         ("Electronics",   60,  200),
    "Planner 2024":        ("Stationery",     8,   25),
}

PRODUCT_NAMES  = list(PRODUCTS.keys())
DATE_FORMATS   = ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%B %d, %Y"]

# ── Messy name variants (simulate real-world data entry inconsistency) ────────
PRODUCT_NAME_VARIANTS = {
    name: [
        name,
        name.lower(),
        name.upper(),
        f"  {name}  ",          # leading/trailing whitespace
        name.replace(" ", "_"), # underscores instead of spaces
    ]
    for name in PRODUCT_NAMES
}

CATEGORY_VARIANTS = {
    "Electronics": ["Electronics", "electronics", "ELECTRONICS", "Electrnics"],
    "Furniture":   ["Furniture",   "furniture",   "FURNITURE",   "Furnitur"],
    "Stationery":  ["Stationery",  "stationery",  "STATIONERY",  "Stationary"],
}


def _random_date_str(start: pd.Timestamp, end: pd.Timestamp) -> str:
    """Return a date string in a randomly chosen format."""
    days  = (end - start).days
    dt    = start + pd.Timedelta(days=random.randint(0, days))
    fmt   = random.choice(DATE_FORMATS)
    return dt.strftime(fmt)


def _messy_product_name(name: str) -> str:
    return random.choice(PRODUCT_NAME_VARIANTS[name])


def _messy_category(category: str) -> str:
    return random.choice(CATEGORY_VARIANTS[category])


def generate_raw_dataset(n_orders: int = 2000, output_path: str | None = None) -> pd.DataFrame:
    """
    Build a messy sales DataFrame with n_orders rows.

    Parameters
    ----------
    n_orders    : number of base order records to generate
    output_path : if supplied, write CSV to this path

    Returns
    -------
    pd.DataFrame with deliberate data-quality issues
    """
    start_date = pd.Timestamp("2023-01-01")
    end_date   = pd.Timestamp("2023-12-31")

    # Generate a pool of customer IDs (some will be repeat customers)
    n_customers  = int(n_orders * 0.4)   # 40 % of orders are from repeat buyers
    customer_ids = [fake.bothify("CUST-####") for _ in range(n_customers)]

    rows = []
    for i in range(n_orders):
        product_name           = random.choice(PRODUCT_NAMES)
        category, price_lo, price_hi = PRODUCTS[product_name]
        unit_price             = round(random.uniform(price_lo, price_hi), 2)
        quantity               = random.randint(1, 10)
        revenue                = round(unit_price * quantity, 2)

        row = {
            "order_id":    f"ORD-{i+1:05d}",
            "customer_id": random.choice(customer_ids),
            "order_date":  _random_date_str(start_date, end_date),
            "product":     _messy_product_name(product_name),
            "category":    _messy_category(category),
            "quantity":    quantity,
            "unit_price":  unit_price,
            "revenue":     revenue,
            "region":      random.choice(["North", "South", "East", "West", None]),
            "payment":     random.choice(["Credit Card", "PayPal", "Bank Transfer", None]),
        }
        rows.append(row)

    df = pd.DataFrame(rows)

    # ── Inject missing values ─────────────────────────────────────────────────
    for col, pct in [("revenue", 0.05), ("unit_price", 0.04),
                     ("category", 0.06), ("customer_id", 0.03)]:
        mask = df.sample(frac=pct, random_state=42).index
        df.loc[mask, col] = np.nan

    # ── Inject duplicates (simulate re-submitted orders) ──────────────────────
    n_dupes  = int(n_orders * 0.05)
    dupe_idx = df.sample(n=n_dupes, random_state=7).index
    df       = pd.concat([df, df.loc[dupe_idx]], ignore_index=True)

    # ── Inject outlier revenues (data-entry errors) ───────────────────────────
    outlier_idx = df.sample(n=15, random_state=3).index
    df.loc[outlier_idx, "revenue"] = df.loc[outlier_idx, "revenue"] * 100

    # ── Shuffle rows to break any ordering assumptions ────────────────────────
    df = df.sample(frac=1, random_state=99).reset_index(drop=True)

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
        print(f"[data_generator] Saved {len(df):,} rows → {output_path}")

    return df


if __name__ == "__main__":
    generate_raw_dataset(output_path="data/raw_sales_data.csv")
