import pandas as pd

REQUIRED_COLUMNS = ["Ticker Symbol", "Quantity", "Buy Price"]


def read_portfolio_excel(file_path):
    """Read a portfolio xlsx file and return it as a validated DataFrame."""
    try:
        df = pd.read_excel(file_path)
    except Exception as error:
        raise ValueError(f"Could not read Excel file: {error}") from error

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(
            f"Excel file is missing required columns: {', '.join(missing_columns)}"
        )

    if df.empty:
        raise ValueError("Excel file has no data rows.")

    empty_tickers = (
        df["Ticker Symbol"].isna() | (df["Ticker Symbol"].astype(str).str.strip() == "")
    )
    if empty_tickers.any():
        raise ValueError("Excel file has rows with an empty Ticker Symbol.")

    return df
