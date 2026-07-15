import pandas as pd

from services.stock_service import get_current_price


def calculate_portfolio(df):
    """Calculate investment, current value, profit/loss and profit % for each stock.

    Expects a DataFrame with "Stock Name", "Quantity" and "Buy Price" columns.
    Adds a final "Portfolio Total" row summarizing the whole portfolio.
    Returns a new DataFrame; the input DataFrame is not modified.
    """
    result = df.copy()

    result["Current Price"] = [
        get_current_price(stock_name) for stock_name in result["Stock Name"]
    ]

    result["Investment Amount"] = result["Quantity"] * result["Buy Price"]
    result["Current Value"] = result["Quantity"] * result["Current Price"]
    result["Profit and Loss"] = result["Current Value"] - result["Investment Amount"]
    result["Profit Percentage"] = (
        result["Profit and Loss"] / result["Investment Amount"] * 100
    )

    total_investment = result["Investment Amount"].sum()
    total_current_value = result["Current Value"].sum()
    total_profit_loss = result["Profit and Loss"].sum()
    total_profit_percentage = (
        (total_profit_loss / total_investment * 100) if total_investment else 0
    )

    total_row = pd.DataFrame([{
        "Stock Name": "Portfolio Total",
        "Quantity": "",
        "Buy Price": "",
        "Current Price": "",
        "Investment Amount": total_investment,
        "Current Value": total_current_value,
        "Profit and Loss": total_profit_loss,
        "Profit Percentage": total_profit_percentage,
    }])

    return pd.concat([result, total_row], ignore_index=True)
