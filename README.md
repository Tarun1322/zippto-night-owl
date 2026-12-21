# Zippto Night Owl

Analysis of Zippto's midnight-to-4 AM grocery delivery across 4 cities (16 weeks of order data, 8 weeks post-launch) and the free-delivery A/B test.

- **Live Dashboard:** [zippto-night-owl-tarun.streamlit.app](https://zippto-night-owl-tarun.streamlit.app)
- **Full Report:** [REPORT.md](REPORT.md)
- **CFO Memo:** [CFO_MEMO.md](CFO_MEMO.md)

## Key Findings

- **Unit economics:** Night orders lose **₹21.52 per order** under the cost sheet formula (**−₹34.44** if refunds are charged in full). Day orders make **₹97.17 per order**. All four cities lose money at night.
- **Experiment:** Free delivery lifted night orders per assigned user by **14.85%**, but did not significantly bring in more unique night users. The weekly lift faded from **36.6%** to roughly **0** by week 8.
- **Recommendation:** End free delivery, pause night delivery in Gurugram and Hyderabad, and test a fee-restored pilot in Bengaluru and Mumbai.

## Data Cleaning

340,249 raw rows were cleaned down to **316,981 delivered orders** (16 weeks):

- **Duplicates:** Deduplicated on `order_id + status`, removing **3,702 rows** (exact-row matching caught only 1,133 because both legacy POS and the new system logged orders).
- **Timestamps:** Converted **102,224 legacy POS rows** from UTC to IST (`+05:30`) before classifying the 00:00–04:00 night window.
- **Refunds:** Linked `<order_id>-R` negative rows back to their original orders so order counts aren't inflated.

## Files in this Repo

- `app.py` — Streamlit dashboard (Plotly)
- `pipeline.py` — Data cleaning and analysis pipeline
- `clean.sql` — Cleaning queries
- `questions.sql` — SQL queries for all 12 business questions
- `make_report.py` — Script to build the report
- `REPORT.md` — Full technical report
- `CFO_MEMO.md` — 1-page CFO memo
- `requirements.txt` — Python dependencies
- `*.csv`, `*.json`, `*.parquet` — Source data and cleaned outputs used by the dashboard

## Run Locally

```bash
git clone [https://github.com/Tarun1322/zippto-night-owl.git](https://github.com/Tarun1322/zippto-night-owl.git)
cd zippto-night-owl
pip install -r requirements.txt
streamlit run app.py
