# LocalStock Intelligence Dashboard v2.0

A data-driven analytics dashboard for kirana store intelligence — built with Streamlit.

## What's new in v2.0

- **Global filters** — city + segment filter in sidebar updates all pages instantly
- **Restock Predictor** — new page ranking categories by urgency for any city/segment
- **Seasonality Calendar** — month-by-month demand heatmap with festival markers
- **Bundle Builder** — pick any product, get WhatsApp-ready bundle offer templates
- **Calculated LTV** — cluster LTV shown as actual ₹ range, not hardcoded text
- **Population-weighted city scoring** — larger markets get appropriate priority
- **Insight callouts** — dynamic key findings auto-generated above every major chart
- **Segment comparison** — compare any two customer clusters side-by-side
- **Shopkeeper summary card** — generate a shareable city briefing card
- **CSV downloads** — every page now exports filtered data
- **Last updated** timestamp in sidebar

## Pages

| Page | Description |
|------|-------------|
| 📊 Executive Overview | KPIs, city breakdown, category popularity, customer frustrations |
| 👥 Customer Segmentation | K-Means clustering, radar charts, segment comparison, calculated LTV |
| 🔗 Product Associations | Market basket analysis + bundle builder with WhatsApp templates |
| 🎯 Conversion Predictor | Classification model to predict platform interest |
| 💰 Spending Power Model | Regression + feature importance to estimate customer monthly spend |
| 🗺️ City & Market Targeting | Population-weighted priority scoring + shopkeeper summary card |
| 📦 Restock Predictor | Weekly restock urgency list per city/segment |
| 📅 Seasonality Calendar | Monthly demand heatmap with festival/harvest overlays |
| 🔮 New Customer Predictor | Upload new customer data and get predictions |

## Setup & Run locally

```bash
git clone https://github.com/YOUR_USERNAME/localstock-dashboard.git
cd localstock-dashboard
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push this repo to GitHub (keep both CSV files in root)
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Click **New app** → select repo → set main file to `app.py`
4. Click **Deploy**

## Project structure

```
localstock-dashboard/
├── app.py                        # Main entry + global filters + navigation
├── data_utils.py                 # Shared constants and helpers
├── page_overview.py              # Executive Overview
├── page_clustering.py            # Customer Segmentation
├── page_association.py           # Product Associations + Bundle Builder
├── page_classification.py        # Conversion Predictor
├── page_regression.py            # Spending Power Model
├── page_city_targeting.py        # City Targeting + Shopkeeper Card
├── page_restock.py               # NEW: Restock Predictor
├── page_seasonality.py           # NEW: Seasonality Calendar
├── page_upload_predict.py        # New Customer Predictor
├── localstock_survey_raw.csv
├── localstock_survey_encoded.csv
├── requirements.txt
└── .streamlit/config.toml
```
