"""
visualizations.py
-----------------
Generates all charts for the e-commerce sales analysis.

Charts produced:
  1.  revenue_trend.png          – Monthly revenue bar + rolling average line
  2.  top_products_revenue.png   – Horizontal bar of top products by revenue
  3.  category_donut.png         – Donut chart: revenue share by category
  4.  customer_segments.png      – Stacked bar: customers + revenue by segment
  5.  new_vs_repeat.png          – Grouped bar: new vs repeat customer metrics
  6.  regional_revenue.png       – Horizontal bar: revenue by region
  7.  payment_methods.png        – Pie chart: revenue by payment method
  8.  price_distribution.png     – KDE plot: unit price distribution by category
"""

import matplotlib
matplotlib.use("Agg")   # non-interactive backend (no display required)

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import pandas as pd
import numpy as np
from pathlib import Path

# ── Global style ───────────────────────────────────────────────────────────────

PALETTE      = ["#2C5F8A", "#3A9BBF", "#F4A636", "#E05C5C", "#5DB87A"]
ACCENT       = "#2C5F8A"
ACCENT2      = "#F4A636"
BG_COLOR     = "#F8F9FA"
GRID_COLOR   = "#E0E0E0"
FONT_TITLE   = {"fontsize": 14, "fontweight": "bold", "color": "#1A1A2E"}
FONT_LABEL   = {"fontsize": 11, "color": "#333333"}

sns.set_theme(style="whitegrid", palette=PALETTE)
plt.rcParams.update({
    "figure.facecolor": BG_COLOR,
    "axes.facecolor":   BG_COLOR,
    "grid.color":       GRID_COLOR,
    "font.family":      "DejaVu Sans",
})


def _save(fig: plt.Figure, path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close(fig)
    print(f"[viz] Saved → {path}")


def _fmt_currency(val: float) -> str:
    if val >= 1_000_000:
        return f"${val/1_000_000:.1f}M"
    elif val >= 1_000:
        return f"${val/1_000:.0f}K"
    return f"${val:.0f}"


# ── 1. Monthly revenue trend ───────────────────────────────────────────────────

def plot_revenue_trend(monthly_df: pd.DataFrame, output_path: str) -> None:
    """
    Bar chart of monthly revenue with a 3-month rolling average overlay.
    Annotates peak month and overall trend direction.
    """
    fig, ax = plt.subplots(figsize=(13, 5))

    x     = np.arange(len(monthly_df))
    bars  = ax.bar(x, monthly_df["revenue"], color=ACCENT, alpha=0.75,
                   width=0.65, label="Monthly Revenue", zorder=2)

    # Rolling average line
    ax.plot(x, monthly_df["revenue_rolling_3m"], color=ACCENT2, linewidth=2.5,
            marker="o", markersize=5, label="3-Month Rolling Avg", zorder=3)

    # Annotate peak month
    peak_idx = monthly_df["revenue"].idxmax()
    ax.annotate(
        f"Peak\n{_fmt_currency(monthly_df.loc[peak_idx,'revenue'])}",
        xy=(peak_idx, monthly_df.loc[peak_idx, "revenue"]),
        xytext=(peak_idx + 0.5, monthly_df.loc[peak_idx, "revenue"] * 1.05),
        fontsize=9, color=ACCENT, fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=ACCENT, lw=1.2),
    )

    ax.set_xticks(x)
    ax.set_xticklabels(monthly_df["month_label"], rotation=45, ha="right", fontsize=9)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: _fmt_currency(v)))
    ax.set_title("Monthly Revenue Trend (2023)", **FONT_TITLE)
    ax.set_xlabel("Month",   **FONT_LABEL)
    ax.set_ylabel("Revenue", **FONT_LABEL)
    ax.legend(framealpha=0.8)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    fig.tight_layout()
    _save(fig, output_path)


# ── 2. Top products by revenue ─────────────────────────────────────────────────

def plot_top_products(top_products_df: pd.DataFrame, output_path: str) -> None:
    """
    Horizontal bar chart of the top 10 products by total revenue.
    Bars are coloured by category.
    """
    df = top_products_df.sort_values("total_revenue").tail(10)

    category_colors = {
        "Electronics": PALETTE[0],
        "Furniture":   PALETTE[2],
        "Stationery":  PALETTE[4],
    }
    colors = df["category"].map(category_colors).fillna(PALETTE[3])

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(df["product"], df["total_revenue"], color=colors, edgecolor="white")

    # Revenue labels at end of bars
    for bar, rev in zip(bars, df["total_revenue"]):
        ax.text(bar.get_width() + bar.get_width() * 0.01,
                bar.get_y() + bar.get_height() / 2,
                _fmt_currency(rev), va="center", fontsize=9, color="#333333")

    # Custom legend for categories
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=v, label=k) for k, v in category_colors.items()]
    ax.legend(handles=legend_elements, loc="lower right", framealpha=0.8)

    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: _fmt_currency(v)))
    ax.set_title("Top Products by Revenue", **FONT_TITLE)
    ax.set_xlabel("Total Revenue", **FONT_LABEL)
    ax.set_ylabel("")
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    fig.tight_layout()
    _save(fig, output_path)


# ── 3. Category revenue donut ──────────────────────────────────────────────────

def plot_category_donut(category_df: pd.DataFrame, output_path: str) -> None:
    """Donut chart showing each category's share of total revenue."""
    fig, ax = plt.subplots(figsize=(7, 7))

    wedge_props = {"width": 0.5, "edgecolor": BG_COLOR, "linewidth": 3}
    wedges, texts, autotexts = ax.pie(
        category_df["total_revenue"],
        labels     = category_df["category"],
        autopct    = "%1.1f%%",
        colors     = PALETTE[:len(category_df)],
        startangle = 90,
        wedgeprops = wedge_props,
        pctdistance= 0.75,
    )
    for t in autotexts:
        t.set_fontsize(11)
        t.set_fontweight("bold")
        t.set_color("white")

    # Centre label
    total = category_df["total_revenue"].sum()
    ax.text(0, 0, f"Total\n{_fmt_currency(total)}", ha="center", va="center",
            fontsize=13, fontweight="bold", color="#1A1A2E")

    ax.set_title("Revenue Share by Category", **FONT_TITLE)
    fig.tight_layout()
    _save(fig, output_path)


# ── 4. Customer segments ───────────────────────────────────────────────────────

def plot_customer_segments(segment_df: pd.DataFrame, output_path: str) -> None:
    """
    Side-by-side bar chart comparing segment share of customers vs revenue.
    """
    x       = np.arange(len(segment_df))
    width   = 0.38
    seg_colors = {
        "Platinum": "#2C5F8A",
        "Gold":     "#F4A636",
        "Silver":   "#8BAEC8",
        "Bronze":   "#C47A3B",
    }
    colors = [seg_colors.get(s, PALETTE[0]) for s in segment_df["segment"]]

    fig, ax = plt.subplots(figsize=(9, 5))

    # Customer share (% of customers)
    cust_pct = segment_df["customers"] / segment_df["customers"].sum() * 100
    b1 = ax.bar(x - width/2, cust_pct, width, label="% of Customers",
                color=colors, alpha=0.9, edgecolor="white")

    # Revenue share
    b2 = ax.bar(x + width/2, segment_df["revenue_share_pct"], width,
                label="% of Revenue", color=colors, alpha=0.5,
                edgecolor="white", hatch="//")

    for bar in list(b1) + list(b2):
        ax.text(bar.get_x() + bar.get_width()/2,
                bar.get_height() + 0.5,
                f"{bar.get_height():.1f}%",
                ha="center", va="bottom", fontsize=8.5)

    ax.set_xticks(x)
    ax.set_xticklabels(segment_df["segment"], fontsize=11)
    ax.set_ylabel("Percentage (%)", **FONT_LABEL)
    ax.set_title("Customer Segmentation: Customers vs Revenue Share", **FONT_TITLE)
    ax.legend(framealpha=0.8)
    ax.set_ylim(0, max(cust_pct.max(), segment_df["revenue_share_pct"].max()) * 1.2)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    fig.tight_layout()
    _save(fig, output_path)


# ── 5. New vs Repeat customers ─────────────────────────────────────────────────

def plot_new_vs_repeat(repeat_df: pd.DataFrame, output_path: str) -> None:
    """Grouped bar: compare revenue and customer count for new vs repeat buyers."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))

    colors = [PALETTE[0], PALETTE[2]]

    # Left: customer count
    axes[0].bar(repeat_df["customer_type"], repeat_df["customers"],
                color=colors, edgecolor="white", width=0.5)
    for i, v in enumerate(repeat_df["customers"]):
        axes[0].text(i, v + v * 0.02, f"{v:,}", ha="center", fontsize=11, fontweight="bold")
    axes[0].set_title("Customers: New vs Repeat", **FONT_TITLE)
    axes[0].set_ylabel("Number of Customers", **FONT_LABEL)
    axes[0].grid(axis="y", linestyle="--", alpha=0.5)

    # Right: avg revenue per customer
    axes[1].bar(repeat_df["customer_type"], repeat_df["avg_revenue_per_customer"],
                color=colors, edgecolor="white", width=0.5)
    for i, v in enumerate(repeat_df["avg_revenue_per_customer"]):
        axes[1].text(i, v + v * 0.02, _fmt_currency(v), ha="center",
                     fontsize=11, fontweight="bold")
    axes[1].set_title("Avg Revenue: New vs Repeat", **FONT_TITLE)
    axes[1].set_ylabel("Avg Revenue per Customer", **FONT_LABEL)
    axes[1].yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda v, _: _fmt_currency(v))
    )
    axes[1].grid(axis="y", linestyle="--", alpha=0.5)

    fig.suptitle("New vs Repeat Customer Analysis", fontsize=15,
                 fontweight="bold", color="#1A1A2E", y=1.02)
    fig.tight_layout()
    _save(fig, output_path)


# ── 6. Regional revenue ────────────────────────────────────────────────────────

def plot_regional_revenue(region_df: pd.DataFrame, output_path: str) -> None:
    """Horizontal bar chart of revenue by sales region."""
    fig, ax = plt.subplots(figsize=(8, 4))

    ax.barh(region_df["region"], region_df["total_revenue"],
            color=PALETTE[:len(region_df)], edgecolor="white")
    for i, (rev, share) in enumerate(
        zip(region_df["total_revenue"], region_df["revenue_share_pct"])
    ):
        ax.text(rev * 1.01, i, f"{_fmt_currency(rev)} ({share}%)",
                va="center", fontsize=9, color="#333333")

    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: _fmt_currency(v)))
    ax.set_title("Revenue by Sales Region", **FONT_TITLE)
    ax.set_xlabel("Total Revenue", **FONT_LABEL)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    fig.tight_layout()
    _save(fig, output_path)


# ── 7. Payment method ──────────────────────────────────────────────────────────

def plot_payment_methods(payment_df: pd.DataFrame, output_path: str) -> None:
    """Pie chart of revenue share by payment method."""
    fig, ax = plt.subplots(figsize=(7, 6))
    wedges, texts, autotexts = ax.pie(
        payment_df["total_revenue"],
        labels     = payment_df["payment_method"],
        autopct    = "%1.1f%%",
        colors     = PALETTE[:len(payment_df)],
        startangle = 140,
        pctdistance= 0.82,
        wedgeprops = {"edgecolor": BG_COLOR, "linewidth": 2},
    )
    for t in autotexts:
        t.set_fontsize(10)
        t.set_fontweight("bold")

    ax.set_title("Revenue by Payment Method", **FONT_TITLE)
    fig.tight_layout()
    _save(fig, output_path)


# ── 8. Unit price distribution ─────────────────────────────────────────────────

def plot_price_distribution(df: pd.DataFrame, output_path: str) -> None:
    """KDE plot of unit price distribution for each product category."""
    fig, ax = plt.subplots(figsize=(9, 5))

    for idx, category in enumerate(df["category"].dropna().unique()):
        subset = df[df["category"] == category]["unit_price"].dropna()
        sns.kdeplot(subset, ax=ax, label=category,
                    color=PALETTE[idx], linewidth=2.5, fill=True, alpha=0.20)

    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.set_title("Unit Price Distribution by Category", **FONT_TITLE)
    ax.set_xlabel("Unit Price (USD)", **FONT_LABEL)
    ax.set_ylabel("Density",          **FONT_LABEL)
    ax.legend(framealpha=0.8)
    ax.grid(linestyle="--", alpha=0.4)
    fig.tight_layout()
    _save(fig, output_path)


# ── Master function ────────────────────────────────────────────────────────────

def generate_all_charts(
    df:          pd.DataFrame,
    monthly_df:  pd.DataFrame,
    top_prod_df: pd.DataFrame,
    category_df: pd.DataFrame,
    segment_df:  pd.DataFrame,
    repeat_df:   pd.DataFrame,
    region_df:   pd.DataFrame,
    payment_df:  pd.DataFrame,
    output_dir:  str = "output/figures",
) -> dict[str, str]:
    """
    Generate and save all visualizations.

    Returns a dict mapping chart name → file path.
    """
    paths = {
        "revenue_trend":      f"{output_dir}/1_revenue_trend.png",
        "top_products":       f"{output_dir}/2_top_products.png",
        "category_donut":     f"{output_dir}/3_category_donut.png",
        "customer_segments":  f"{output_dir}/4_customer_segments.png",
        "new_vs_repeat":      f"{output_dir}/5_new_vs_repeat.png",
        "regional_revenue":   f"{output_dir}/6_regional_revenue.png",
        "payment_methods":    f"{output_dir}/7_payment_methods.png",
        "price_distribution": f"{output_dir}/8_price_distribution.png",
    }

    plot_revenue_trend(monthly_df,    paths["revenue_trend"])
    plot_top_products(top_prod_df,    paths["top_products"])
    plot_category_donut(category_df,  paths["category_donut"])
    plot_customer_segments(segment_df,paths["customer_segments"])
    plot_new_vs_repeat(repeat_df,     paths["new_vs_repeat"])
    plot_regional_revenue(region_df,  paths["regional_revenue"])
    plot_payment_methods(payment_df,  paths["payment_methods"])
    plot_price_distribution(df,       paths["price_distribution"])

    print(f"\n[viz] All {len(paths)} charts saved to '{output_dir}/'")
    return paths
