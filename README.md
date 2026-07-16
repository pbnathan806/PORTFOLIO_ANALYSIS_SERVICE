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

## AI Portfolio Assistant (v4.0)

After analyzing a portfolio, you can ask plain-English questions about it in
the **AI Portfolio Assistant** section, e.g. "Analyze my portfolio", "Why is
my risk score low?", or "Explain my sector allocation". A simple query
classifier routes each question to a dedicated agent (risk, health, sector,
benchmark, or portfolio), which explains the existing deterministic
analytics using Groq. The assistant only ever explains numbers already
calculated by the app - it never recommends buying/selling stocks, predicts
prices or returns, or gives financial advice.

To enable AI explanations, set an environment variable before running the
app:

```bash
export GROQ_API_KEY=your-groq-api-key   # get a free key at console.groq.com
```

For local development, you can instead copy `.env.example` to `.env` and
fill in your key - the app loads it automatically on startup via
`python-dotenv`. `.env` is gitignored, so your key never gets committed.
On Render, set `GROQ_API_KEY` as an environment variable instead (see
"Deploy to Render" below); `.env` files aren't needed there.

If `GROQ_API_KEY` is not set (or Groq is temporarily unavailable), the app
keeps working normally - all analytics, charts, and the deterministic
**Overall Portfolio Summary** section still display, and the assistant
falls back to plain template text built from the same numbers.

## Deploy to Render

1. Push this repository to GitHub (or GitLab).
2. In the Render dashboard, create a new **Web Service** and connect the repo.
3. Set:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python app.py`
4. Under **Environment**, add `GROQ_API_KEY` (and optionally `GROQ_MODEL`) so
   the AI Portfolio Assistant can generate explanations. Render sets `PORT`
   automatically, and `app.py` already reads it via `os.environ.get("PORT", 7860)`.
5. Deploy. The app works fine on Render's free tier - the only outbound
   calls are to `yfinance` and, if configured, the Groq API.

Without `GROQ_API_KEY` set, the app still runs normally - see the AI
Portfolio Assistant section above for the deterministic fallback behavior.
