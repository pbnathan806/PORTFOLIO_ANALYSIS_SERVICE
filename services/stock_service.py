import json
import os

import yfinance as yf

BENCHMARK_SYMBOLS = {
    "NIFTY50": "^NSEI",
    "NIFTY NEXT 50": "^NSMIDCP",
    "NIFTY500": "^CRSLDX",
}

SECTOR_CACHE_FILE = "sector_cache.json"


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


def _load_sector_cache():
    """Load the local sector cache, returning an empty cache if it is missing or unreadable."""
    if not os.path.exists(SECTOR_CACHE_FILE):
        return {}
    try:
        with open(SECTOR_CACHE_FILE, "r") as cache_file:
            return json.load(cache_file)
    except Exception:
        return {}


def _save_sector_cache(cache):
    try:
        with open(SECTOR_CACHE_FILE, "w") as cache_file:
            json.dump(cache, cache_file, indent=2)
    except Exception:
        pass


def get_sector_map(nse_symbols):
    """Fetch the sector for each NSE symbol, using the local cache first.

    Expects symbols already in Yahoo Finance format, e.g. "TCS.NS". Returns a
    dict of {nse_symbol: sector_or_None}. Newly fetched sectors are saved to
    the cache; failed lookups return None and are not cached, so they are
    retried on the next run instead of being permanently stuck.
    """
    cache = _load_sector_cache()
    sectors = {}
    cache_updated = False

    for symbol in nse_symbols:
        if symbol in cache:
            sectors[symbol] = cache[symbol]
            continue

        try:
            sector = yf.Ticker(symbol).info.get("sector")
        except Exception:
            sector = None

        sectors[symbol] = sector
        if sector:
            cache[symbol] = sector
            cache_updated = True

    if cache_updated:
        _save_sector_cache(cache)

    return sectors
