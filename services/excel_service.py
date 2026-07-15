import pandas as pd

REQUIRED_COLUMNS = ["Stock Name", "Quantity", "Buy Price"]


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

    return df
