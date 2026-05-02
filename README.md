# E-Commerce Sales Analysis

A complete, end-to-end Python data analysis project covering data ingestion, cleaning, exploratory analysis, SQL querying, visualization, and automated PDF reporting — built following professional data science best practices.

---

## Project Overview

This project simulates a real-world e-commerce analytics workflow. Starting from a raw, messy CSV dataset (missing values, duplicates, inconsistent formats), it produces a publication-ready business report with 8 data visualizations and actionable strategic recommendations.

**Key results from the 2023 dataset:**
- **$1.64M** total revenue across **1,889** orders from **694** unique customers
- Top revenue driver: **Standing Desk** (23.1% share)
- Repeat buyers generate **3.3× more revenue** per customer than new buyers
- **Platinum segment** (70 customers) accounts for **33.65%** of all revenue

---

## Project Structure

```
ecommerce-analysis/
│
├── data/
│   └── raw_sales_data.csv          # Raw synthetic dataset (2,100 rows, intentionally messy)
│
├── output/
│   ├── cleaned_data.csv            # Cleaned, analysis-ready dataset (1,889 rows)
│   ├── business_report.txt         # Plain-text business report
│   ├── business_report.pdf         # Formatted PDF report with embedded charts
│   └── figures/
│       ├── 1_revenue_trend.png
│       ├── 2_top_products.png
│       ├── 3_category_donut.png
│       ├── 4_customer_segments.png
│       ├── 5_new_vs_repeat.png
│       ├── 6_regional_revenue.png
│       ├── 7_payment_methods.png
│       └── 8_price_distribution.png
│
├── src/
│   ├── __init__.py
│   ├── data_generator.py           # Synthetic messy dataset generation
│   ├── data_cleaning.py            # Full cleaning pipeline (pandas)
│   ├── eda.py                      # EDA: KPIs, trends, segmentation
│   ├── sql_analysis.py             # SQLite analytical queries
│   ├── visualizations.py           # Matplotlib/Seaborn charts
│   ├── report.py                   # Plain-text business report
│   └── pdf_report.py               # Formatted PDF report (ReportLab)
│
├── main.py                         # Pipeline orchestrator
└── requirements.txt
```

---

## Methodology

### 1. Data Generation
A synthetic dataset of 2,000 orders is generated using the `Faker` library with deliberate data quality issues:
- **4 mixed date formats** (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM-DD-YYYY`, `Month DD, YYYY`)
- Mixed-case and whitespace-padded product names
- Category label typos (`Electrnics`, `Stationary`, `Furnitur`)
- ~5% missing values across key columns
- ~5% duplicate order rows
- 15 revenue outliers (data-entry errors inflated ×100)

### 2. Data Cleaning (pandas)
| Issue | Action |
|---|---|
| Mixed date formats | Multi-format parsing with fallback to `NaT` |
| Product name inconsistency | Strip → lowercase → canonical mapping |
| Category typos | Dictionary mapping to standard labels |
| Missing `unit_price` | Imputed from product-level median |
| Missing `revenue` | Recomputed as `qty × unit_price`, else global median |
| Missing `customer_id` | Sentinel value `CUST-UNKNOWN` applied |
| Revenue outliers | IQR fence (k=3) — Tukey's extreme-outlier method |
| Exact duplicates | Dropped with `drop_duplicates()` |

**Result:** 2,100 raw rows → 1,889 clean rows (90% retention rate)

### 3. Exploratory Data Analysis
- Business KPIs: total revenue, AOV, revenue per customer, units sold
- Monthly revenue trend with 3-month rolling average
- Top products ranked by revenue and units sold
- Category performance breakdown
- Customer segmentation by spend tier (Bronze / Silver / Gold / Platinum)
- Regional revenue distribution

### 4. SQL Analysis (SQLite)
Five analytical queries executed against an in-memory SQLite database:
1. **Monthly revenue** — orders, units, revenue, avg order value by month
2. **New vs repeat customers** — cohort classification based on active purchase months
3. **Payment method revenue** — revenue share with window function `SUM() OVER ()`
4. **Product revenue ranking** — `RANK()` window function + cumulative ABC share
5. **3-month rolling average** — `AVG() OVER (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)`

### 5. Visualizations (Matplotlib + Seaborn)
| Chart | Description |
|---|---|
| Revenue Trend | Bar + rolling average line, peak annotation |
| Top Products | Horizontal bar, colour-coded by category |
| Category Donut | Revenue share donut with centre label |
| Customer Segments | Side-by-side bars: % customers vs % revenue |
| New vs Repeat | Grouped bars: headcount + avg revenue |
| Regional Revenue | Horizontal bar with share labels |
| Payment Methods | Pie chart with percentage labels |
| Price Distribution | KDE density plot by category |

### 6. PDF Report (ReportLab)
A multi-page, branded PDF report is generated programmatically using ReportLab 4.5, including:
- Styled cover page
- KPI summary table
- Data quality assessment table
- All 8 charts embedded with captions
- SQL results tables
- Strategic recommendations section
- Methodology appendix

---

## Setup & Usage

### Requirements
- Python 3.9+
- Dependencies listed in `requirements.txt`

### Installation

```bash
git clone https://github.com/<your-username>/ecommerce-sales-analysis.git
cd ecommerce-sales-analysis/ecommerce-analysis
pip install -r requirements.txt
```

### Run the Full Pipeline

```bash
python main.py
```

This executes all 6 stages in sequence and outputs:
- `data/raw_sales_data.csv` — generated raw dataset
- `output/cleaned_data.csv` — cleaned dataset
- `output/figures/*.png` — all 8 visualizations
- `output/business_report.txt` — plain-text report
- `output/business_report.pdf` — formatted PDF report

### Run Individual Modules

```python
# Generate only the dataset
from src.data_generator import generate_raw_dataset
df = generate_raw_dataset(n_orders=5000)

# Clean only
from src.data_cleaning import load_and_clean
clean_df = load_and_clean("data/raw_sales_data.csv")

# EDA only
from src.eda import compute_kpis, monthly_revenue_trend
kpis = compute_kpis(clean_df)
```

---

## Key Business Insights

### Revenue
- Full-year revenue: **$1.64M** across 12 months
- Peak month: **August 2023** ($163K)
- H2 outperformed H1 by **1.6%**, indicating positive momentum

### Products
- Top 4 SKUs represent **77%** of total revenue (Pareto principle confirmed)
- **Electronics** and **Furniture** account for **98%** of revenue combined
- Stationery (25% of SKUs) contributes only **1.9%** of revenue

### Customers
- **503 repeat buyers** drive 89% of identified customer revenue
- Average repeat buyer spend: **$2,833** vs **$849** for new buyers (3.3× uplift)
- **Platinum segment** (70 customers) generates **33.65%** of all revenue

### Regional & Payments
- Revenue balanced across 4 regions (South 27.8%, North 24.9%, West 23.9%, East 23.3%)
- Credit Card leads payment methods at **27%** of revenue

---

## Strategic Recommendations

1. **Expand high-margin Electronics & Furniture** — deepen stock on top SKUs and create bundle promotions
2. **Launch a repeat-buyer loyalty programme** — accelerate migration from New → Platinum segments
3. **Capitalise on August peak** — pre-position inventory and front-load Q3 marketing spend
4. **Recover Q4 softness** — holiday bundles, instalment payment options, extended return policies
5. **Protect the Platinum segment** — VIP service tier, dedicated account management
6. **Fix data quality at source** — API-level input validation in the order management system

---

## Tech Stack

| Tool | Purpose |
|---|---|
| Python 3.11 | Core language |
| pandas | Data loading, cleaning, and aggregation |
| NumPy | Numerical operations |
| SQLite (stdlib) | In-memory analytical SQL queries |
| Matplotlib | Chart rendering |
| Seaborn | Statistical visualizations |
| ReportLab | PDF report generation |
| Faker | Synthetic data generation |

---

## License

MIT License — free to use, modify, and distribute.
