# Zippto Night Owl

**Are late-night orders making money? No.** -₹21.52 per night order vs +₹97.17 by day. Free delivery lifted night orders 14.9%, cut margin, and the lift was gone by week 8. Recommendation in `reports/CFO_MEMO.md`.

```bash
pip install -r requirements.txt
python pipeline.py      # raw -> data/cleaned, with sanity checks
python make_report.py   # rebuilds reports/REPORT.md
streamlit run app.py
```

Deploy: push to GitHub (include `data/cleaned/`), then point Streamlit Community Cloud at `app.py`. Check that you're allowed to publish the data before making the repo public.

SQL lives in `sql/`. Full detail is in `reports/REPORT.md`.
