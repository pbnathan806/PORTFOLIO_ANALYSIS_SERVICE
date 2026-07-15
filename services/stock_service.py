import yfinance as yf


def get_current_price(stock_symbol):
    """Fetch the current price for a stock symbol using yfinance.

    Returns the price as a float, or None if the price could not be fetched.
    NSE stocks should be passed with the ".NS" suffix, e.g. "TCS.NS".
    """
    try:
        ticker = yf.Ticker(stock_symbol)
        price = ticker.fast_info["last_price"]
    except Exception:
        return None

    if price is None:
        return None

    return float(price)
