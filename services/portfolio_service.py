import pandas as pd

from services.stock_service import get_current_price, to_nse_symbol


def calculate_portfolio(df):
    """Calculate investment, current value, profit/loss and profit % for each stock.

    Expects a DataFrame with "Ticker Symbol", "Quantity" and "Buy Price" columns.
    Each ticker symbol is converted to NSE format before fetching its price.
    Stocks whose price could not be fetched are marked "INVALID SYMBOL" and are
    excluded from the "Portfolio Total" row, but still appear in the result.
    Returns a tuple of (result_df, invalid_symbols).
    """
    result = df.copy()

    prices = [
        get_current_price(to_nse_symbol(ticker_symbol))
        for ticker_symbol in result["Ticker Symbol"]
    ]
    result["Status"] = ["SUCCESS" if price is not None else "INVALID SYMBOL" for price in prices]
    result["Current Price"] = prices

    result["Investment Amount"] = result["Quantity"] * result["Buy Price"]
    result["Current Value"] = result["Quantity"] * result["Current Price"]
    result["Profit and Loss"] = result["Current Value"] - result["Investment Amount"]
    result["Profit Percentage"] = (
        result["Profit and Loss"] / result["Investment Amount"] * 100
    )

    valid_rows = result[result["Status"] == "SUCCESS"]
    total_investment = valid_rows["Investment Amount"].sum()
    total_current_value = valid_rows["Current Value"].sum()
    total_profit_loss = valid_rows["Profit and Loss"].sum()
    total_profit_percentage = (
        (total_profit_loss / total_investment * 100) if total_investment else 0
    )

    total_row = pd.DataFrame([{
        "Ticker Symbol": "Portfolio Total",
        "Quantity": "",
        "Buy Price": "",
        "Current Price": "",
        "Status": "",
        "Investment Amount": total_investment,
        "Current Value": total_current_value,
        "Profit and Loss": total_profit_loss,
        "Profit Percentage": total_profit_percentage,
    }])

    result_with_total = pd.concat([result, total_row], ignore_index=True)
    invalid_symbols = result.loc[result["Status"] == "INVALID SYMBOL", "Ticker Symbol"].tolist()

    return result_with_total, invalid_symbols
