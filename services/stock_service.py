import yfinance as yf

BENCHMARK_SYMBOLS = {
    "NIFTY50": "^NSEI",
    "NIFTY NEXT 50": "^NSMIDCP",
    "NIFTY500": "^CRSLDX",
}


def to_nse_symbol(ticker_symbol):
    """Convert a raw NSE ticker symbol into Yahoo Finance format, e.g. TCS -> TCS.NS."""
    symbol = str(ticker_symbol).strip().upper()
    if symbol.endswith(".NS"):
        return symbol
    return f"{symbol}.NS"


def get_current_price(nse_symbol):
    """Fetch the latest closing price for an NSE symbol using yfinance.

    Expects the symbol already in Yahoo Finance format, e.g. "TCS.NS".
    Returns the price rounded to two decimal places, or None if the price
    could not be fetched (e.g. an invalid ticker symbol).
    """
    try:
        stock = yf.Ticker(nse_symbol)
        history = stock.history(period="1d")
    except Exception:
        return None

    if history.empty:
        return None

    latest_close = history["Close"].iloc[-1]
    return round(float(latest_close), 2)


def get_benchmark_return(symbol):
    """Fetch a benchmark index's 1-year trailing return percentage.

    Returns the percentage change from its closing price about a year ago to
    the latest closing price, or None if the data could not be fetched
    (e.g. an unsupported index symbol).
    """
    try:
        index = yf.Ticker(symbol)
        history = index.history(period="1y")
    except Exception:
        return None

    if history.empty or len(history) < 2:
        return None

    start_price = history["Close"].iloc[0]
    end_price = history["Close"].iloc[-1]
    if start_price == 0:
        return None

    return round((end_price - start_price) / start_price * 100, 2)
