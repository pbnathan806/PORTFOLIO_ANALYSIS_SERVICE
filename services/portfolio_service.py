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


def calculate_portfolio_summary(result_df):
    """Calculate overall totals from the "Portfolio Total" row."""
    total_row = result_df.iloc[-1]
    number_of_stocks = len(result_df[result_df["Status"] == "SUCCESS"])

    return {
        "total_investment": total_row["Investment Amount"],
        "current_value": total_row["Current Value"],
        "total_profit_loss": total_row["Profit and Loss"],
        "total_profit_percentage": total_row["Profit Percentage"],
        "number_of_stocks": number_of_stocks,
    }


def calculate_allocation(result_df):
    """Calculate each valid stock's share of the total current portfolio value."""
    stocks = result_df[result_df["Status"] == "SUCCESS"].copy()
    total_current_value = stocks["Current Value"].sum()

    if total_current_value == 0:
        stocks["Allocation Percentage"] = 0.0
    else:
        stocks["Allocation Percentage"] = stocks["Current Value"] / total_current_value * 100

    return stocks[["Ticker Symbol", "Allocation Percentage"]].reset_index(drop=True)


def get_top_gainer(result_df):
    """Return the stock with the highest profit percentage, or None if there are no valid stocks."""
    stocks = result_df[result_df["Status"] == "SUCCESS"]
    if stocks.empty:
        return None

    top_row = stocks.loc[stocks["Profit Percentage"].idxmax()]
    return {"symbol": top_row["Ticker Symbol"], "profit_percentage": top_row["Profit Percentage"]}


def get_top_loser(result_df):
    """Return the stock with the lowest profit percentage, or None if there are no valid stocks."""
    stocks = result_df[result_df["Status"] == "SUCCESS"]
    if stocks.empty:
        return None

    bottom_row = stocks.loc[stocks["Profit Percentage"].idxmin()]
    return {"symbol": bottom_row["Ticker Symbol"], "profit_percentage": bottom_row["Profit Percentage"]}


def get_highest_holding(allocation_df):
    """Return the stock with the largest portfolio allocation, or None if the portfolio is empty."""
    if allocation_df.empty:
        return None

    top_row = allocation_df.loc[allocation_df["Allocation Percentage"].idxmax()]
    return {"symbol": top_row["Ticker Symbol"], "allocation_percentage": top_row["Allocation Percentage"]}


def get_lowest_holding(allocation_df):
    """Return the stock with the smallest portfolio allocation, or None if the portfolio is empty."""
    if allocation_df.empty:
        return None

    bottom_row = allocation_df.loc[allocation_df["Allocation Percentage"].idxmin()]
    return {"symbol": bottom_row["Ticker Symbol"], "allocation_percentage": bottom_row["Allocation Percentage"]}


def calculate_health_score(number_of_stocks, highest_allocation, total_profit_loss):
    """Calculate a simple rule based portfolio health score out of 10.

    Rules (2 points each): more than 10 stocks, no stock over 40% allocation,
    positive overall returns, at least 5 stocks, and the top holding under 25%
    allocation (used here as the "well diversified" rule).
    """
    score = 0

    if number_of_stocks > 10:
        score += 2
    if highest_allocation <= 40:
        score += 2
    if total_profit_loss > 0:
        score += 2
    if number_of_stocks >= 5:
        score += 2
    if highest_allocation <= 25:
        score += 2

    return score


def build_portfolio_remarks(number_of_stocks, highest_allocation, total_profit_loss):
    """Build a short list of plain English remarks describing the portfolio."""
    remarks = []

    if highest_allocation <= 25:
        remarks.append("Portfolio diversification is GOOD.")
    else:
        remarks.append("Portfolio diversification needs improvement.")

    remarks.append(
        "Portfolio returns are POSITIVE." if total_profit_loss > 0 else "Portfolio returns are NEGATIVE."
    )

    if highest_allocation > 50:
        remarks.append("More than 50% of the portfolio is invested in one stock.")
        remarks.append("Concentration risk is HIGH.")
    elif highest_allocation > 40:
        remarks.append("Concentration risk is MODERATE.")
    else:
        remarks.append("Concentration risk is LOW.")

    if number_of_stocks < 5:
        remarks.append(f"Portfolio has only {number_of_stocks} stocks.")

    return remarks


def get_portfolio_analytics(result_df):
    """Calculate all portfolio analytics: summary, top/bottom stocks, allocation,
    health score and remarks. Expects the DataFrame returned by calculate_portfolio.
    """
    summary = calculate_portfolio_summary(result_df)
    allocation_df = calculate_allocation(result_df)

    highest_allocation = (
        allocation_df["Allocation Percentage"].max() if not allocation_df.empty else 0
    )

    return {
        "summary": summary,
        "top_gainer": get_top_gainer(result_df),
        "top_loser": get_top_loser(result_df),
        "highest_holding": get_highest_holding(allocation_df),
        "lowest_holding": get_lowest_holding(allocation_df),
        "allocation": allocation_df,
        "health_score": calculate_health_score(
            summary["number_of_stocks"], highest_allocation, summary["total_profit_loss"]
        ),
        "remarks": build_portfolio_remarks(
            summary["number_of_stocks"], highest_allocation, summary["total_profit_loss"]
        ),
    }
