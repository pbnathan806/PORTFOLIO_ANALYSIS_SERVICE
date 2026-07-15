---
title: Portfolio Analysis Service
emoji: 📈
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.20.0
app_file: app.py
pinned: false
---

# Portfolio Analysis Service

An MVP stock portfolio tracker. Upload an Excel file with your holdings and
get current prices, investment value, and profit/loss calculated
automatically.

## How it works

1. Upload an `.xlsx` file with these columns: `Stock Name`, `Quantity`, `Buy Price`.
2. Click **Analyze Portfolio**.
3. The app fetches current prices with `yfinance` and shows totals for
   investment, current value, profit/loss, and profit percentage.

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Then open the local URL shown in the terminal.

## Deploy to Hugging Face Spaces

1. Create a new Space and choose the **Gradio** SDK.
2. Push this repository's files to the Space (or upload them in the Space's
   "Files" tab).
3. The Space builds automatically and installs everything listed in
   `requirements.txt`.

That's it — no extra configuration is needed.
