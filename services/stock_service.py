import yfinance as yf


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
