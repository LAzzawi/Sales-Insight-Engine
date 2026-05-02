"""
sql_analysis.py
---------------
Runs analytical SQL queries against the cleaned dataset loaded into an
in-memory SQLite database.

Queries provided:
  1. Monthly revenue summary
  2. New vs repeat customers (first-purchase cohort analysis)
  3. Revenue by payment method
  4. Product ranking by revenue (window function via CTE)
  5. Rolling 3-month average revenue
"""

import sqlite3
import pandas as pd


# ── Database setup ─────────────────────────────────────────────────────────────

def _create_connection() -> sqlite3.Connection:
    """Return an in-memory SQLite connection."""
    return sqlite3.connect(":memory:")


def load_into_sqlite(df: pd.DataFrame) -> sqlite3.Connection:
    """
    Load a cleaned DataFrame into an in-memory SQLite database.

    Tables created:
      sales  – one row per order line

    Returns the open connection (caller is responsible for closing).
    """
    conn = _create_connection()
    df.to_sql("sales", conn, index=False, if_exists="replace")
    print("[sql] Loaded sales table into SQLite "
          f"({len(df):,} rows, {len(df.columns)} columns)")
    return conn


# ── Individual analytical queries ──────────────────────────────────────────────

def monthly_revenue_sql(conn: sqlite3.Connection) -> pd.DataFrame:
    """
    Monthly revenue, order count, and units sold.
    Uses strftime to group by YYYY-MM, compatible with SQLite.
    """
    query = """
        SELECT
            strftime('%Y-%m', order_date)   AS month,
            COUNT(DISTINCT order_id)        AS orders,
            SUM(quantity)                   AS units_sold,
            ROUND(SUM(revenue), 2)          AS total_revenue,
            ROUND(AVG(revenue), 2)          AS avg_order_revenue
        FROM   sales
        WHERE  order_date IS NOT NULL
        GROUP  BY month
        ORDER  BY month
    """
    return pd.read_sql_query(query, conn)


def new_vs_repeat_customers(conn: sqlite3.Connection) -> pd.DataFrame:
    """
    Classify customers as NEW (only one order month) or REPEAT (multiple months).
    Then compare revenue contribution of each cohort.

    A customer is 'repeat' if they appear in more than one distinct calendar month.
    """
    query = """
        WITH customer_months AS (
            SELECT
                customer_id,
                COUNT(DISTINCT strftime('%Y-%m', order_date)) AS active_months,
                COUNT(DISTINCT order_id)                      AS total_orders,
                ROUND(SUM(revenue), 2)                        AS total_revenue
            FROM   sales
            WHERE  customer_id != 'CUST-UNKNOWN'
            GROUP  BY customer_id
        ),
        labelled AS (
            SELECT
                customer_id,
                CASE WHEN active_months > 1 THEN 'Repeat' ELSE 'New' END AS customer_type,
                total_orders,
                total_revenue
            FROM customer_months
        )
        SELECT
            customer_type,
            COUNT(customer_id)          AS customers,
            ROUND(AVG(total_orders), 2) AS avg_orders_per_customer,
            ROUND(AVG(total_revenue),2) AS avg_revenue_per_customer,
            ROUND(SUM(total_revenue),2) AS total_revenue
        FROM  labelled
        GROUP BY customer_type
        ORDER BY total_revenue DESC
    """
    return pd.read_sql_query(query, conn)


def revenue_by_payment_method(conn: sqlite3.Connection) -> pd.DataFrame:
    """Revenue and order count split by payment method."""
    query = """
        SELECT
            COALESCE(payment, 'Unknown')    AS payment_method,
            COUNT(DISTINCT order_id)        AS orders,
            ROUND(SUM(revenue), 2)          AS total_revenue,
            ROUND(AVG(revenue), 2)          AS avg_order_revenue,
            ROUND(
                100.0 * SUM(revenue) /
                SUM(SUM(revenue)) OVER (), 2
            )                               AS revenue_share_pct
        FROM   sales
        GROUP  BY payment_method
        ORDER  BY total_revenue DESC
    """
    return pd.read_sql_query(query, conn)


def product_revenue_ranking(conn: sqlite3.Connection) -> pd.DataFrame:
    """
    Rank every product by total revenue using a window function (RANK).
    Also returns cumulative revenue share (useful for ABC analysis).
    """
    query = """
        WITH product_totals AS (
            SELECT
                product,
                category,
                COUNT(DISTINCT order_id)   AS orders,
                SUM(quantity)              AS units_sold,
                ROUND(SUM(revenue), 2)     AS total_revenue
            FROM   sales
            GROUP  BY product, category
        ),
        ranked AS (
            SELECT
                *,
                RANK() OVER (ORDER BY total_revenue DESC) AS revenue_rank,
                ROUND(
                    100.0 * SUM(total_revenue) OVER (
                        ORDER BY total_revenue DESC
                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                    ) / SUM(total_revenue) OVER (), 2
                ) AS cumulative_share_pct
            FROM product_totals
        )
        SELECT * FROM ranked ORDER BY revenue_rank
    """
    return pd.read_sql_query(query, conn)


def rolling_3month_revenue(conn: sqlite3.Connection) -> pd.DataFrame:
    """
    Compute a 3-month rolling average revenue using SQLite window functions.
    Note: SQLite supports window functions from version 3.25+.
    """
    query = """
        WITH monthly AS (
            SELECT
                strftime('%Y-%m', order_date) AS month,
                ROUND(SUM(revenue), 2)        AS revenue
            FROM   sales
            WHERE  order_date IS NOT NULL
            GROUP  BY month
            ORDER  BY month
        )
        SELECT
            month,
            revenue,
            ROUND(
                AVG(revenue) OVER (
                    ORDER BY month
                    ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
                ), 2
            ) AS rolling_3m_avg
        FROM monthly
    """
    return pd.read_sql_query(query, conn)


# ── Convenience: run all queries ───────────────────────────────────────────────

def run_all_queries(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    """
    Execute every analytical query and return results in a named dict.
    """
    results = {
        "monthly_revenue":         monthly_revenue_sql(conn),
        "new_vs_repeat_customers": new_vs_repeat_customers(conn),
        "payment_method_revenue":  revenue_by_payment_method(conn),
        "product_ranking":         product_revenue_ranking(conn),
        "rolling_3m_revenue":      rolling_3month_revenue(conn),
    }
    for name, df in results.items():
        print(f"\n[sql] Query: {name}\n{df.to_string(index=False)}")
    return results
