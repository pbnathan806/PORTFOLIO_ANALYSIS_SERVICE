import pandas as pd

from services.stock_service import (
    BENCHMARK_SYMBOLS,
    get_benchmark_return,
    get_current_price,
    get_sector_map,
    to_nse_symbol,
)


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

    Rules (2 points each): 10 or more stocks, no stock over 40% allocation,
    positive overall returns, at least 5 stocks, and the top holding under 25%
    allocation (used here as the "reasonably diversified" rule).
    """
    score = 0

    if number_of_stocks >= 10:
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


def calculate_health_indicator(health_score):
    """Map a health score out of 10 to a simple status label."""
    if health_score >= 9:
        return "EXCELLENT"
    if health_score >= 7:
        return "GOOD"
    if health_score >= 5:
        return "AVERAGE"
    return "NEEDS IMPROVEMENT"


def calculate_diversification_status(number_of_stocks, highest_allocation):
    """Return "GOOD" if the portfolio is well diversified, otherwise "WARNING"."""
    if number_of_stocks >= 10 and highest_allocation <= 25:
        return "GOOD"
    return "WARNING"


def calculate_concentration_risk(highest_allocation):
    """Return "LOW", "MEDIUM" or "HIGH" based on the largest single allocation."""
    if highest_allocation > 50:
        return "HIGH"
    if highest_allocation > 30:
        return "MEDIUM"
    return "LOW"


def build_portfolio_remarks(number_of_stocks, diversification_status, concentration_risk, total_profit_loss):
    """Build a short list of plain English remarks describing the portfolio."""
    remarks = []

    remarks.append(
        "Portfolio returns are positive." if total_profit_loss > 0 else "Portfolio returns are negative."
    )

    if diversification_status == "GOOD":
        remarks.append("Portfolio diversification is GOOD.")
    else:
        remarks.append("Portfolio diversification needs improvement.")

    if number_of_stocks < 5:
        remarks.append("Portfolio contains very few stocks.")

    if concentration_risk == "HIGH":
        remarks.append("Portfolio is highly concentrated.")
    remarks.append(f"Concentration risk is {concentration_risk}.")

    return remarks


def calculate_profit_analysis(result_df):
    """Count stocks in profit/loss (by amount) and with positive/negative returns (by percentage)."""
    stocks = result_df[result_df["Status"] == "SUCCESS"]

    return {
        "stocks_in_profit": int((stocks["Profit and Loss"] > 0).sum()),
        "stocks_in_loss": int((stocks["Profit and Loss"] < 0).sum()),
        "stocks_positive_returns": int((stocks["Profit Percentage"] > 0).sum()),
        "stocks_negative_returns": int((stocks["Profit Percentage"] < 0).sum()),
    }


def calculate_average_return(result_df):
    """Calculate the simple (unweighted) average of each stock's profit percentage."""
    stocks = result_df[result_df["Status"] == "SUCCESS"]
    if stocks.empty:
        return 0.0
    return stocks["Profit Percentage"].mean()


def get_highest_profit_contributor(result_df):
    """Return the stock that contributed the most profit amount, or None if there are no valid stocks."""
    stocks = result_df[result_df["Status"] == "SUCCESS"]
    if stocks.empty:
        return None

    top_row = stocks.loc[stocks["Profit and Loss"].idxmax()]
    return {"symbol": top_row["Ticker Symbol"], "profit_amount": top_row["Profit and Loss"]}


def get_highest_loss_contributor(result_df):
    """Return the stock that contributed the most loss amount, or None if there are no valid stocks."""
    stocks = result_df[result_df["Status"] == "SUCCESS"]
    if stocks.empty:
        return None

    bottom_row = stocks.loc[stocks["Profit and Loss"].idxmin()]
    return {"symbol": bottom_row["Ticker Symbol"], "loss_amount": bottom_row["Profit and Loss"]}


def calculate_profit_distribution(result_df):
    """Bucket valid stocks by profit percentage into simple ranges."""
    percentages = result_df.loc[result_df["Status"] == "SUCCESS", "Profit Percentage"]

    return {
        "above_20": int((percentages > 20).sum()),
        "between_10_20": int(((percentages >= 10) & (percentages <= 20)).sum()),
        "between_0_10": int(((percentages >= 0) & (percentages < 10)).sum()),
        "negative": int((percentages < 0).sum()),
    }


def build_portfolio_insights(profit_analysis, average_return, highest_profit_contributor, total_profit_amount, number_of_stocks):
    """Build a short list of simple, rule based GOOD/WARNING insights."""
    insights = []
    if number_of_stocks == 0:
        return insights

    if profit_analysis["stocks_positive_returns"] > number_of_stocks / 2:
        insights.append({"type": "GOOD", "message": "Majority of stocks are generating positive returns."})
    if profit_analysis["stocks_negative_returns"] > number_of_stocks / 2:
        insights.append({"type": "WARNING", "message": "More than 50% of the portfolio is generating losses."})

    if average_return >= 15:
        insights.append({"type": "GOOD", "message": "Portfolio returns are healthy."})
    elif average_return < 0:
        insights.append({"type": "WARNING", "message": "Portfolio returns are below expectations."})

    if highest_profit_contributor and total_profit_amount > 0:
        contributor_share = highest_profit_contributor["profit_amount"] / total_profit_amount
        if contributor_share >= 0.5:
            insights.append({"type": "WARNING", "message": "Majority of profits are generated by a single stock."})
        elif profit_analysis["stocks_in_profit"] >= 2:
            insights.append({"type": "GOOD", "message": "Profit is distributed across multiple stocks."})

    return insights


def get_benchmark_returns():
    """Fetch 1-year trailing returns for all benchmark indices.

    Returns a dict of {benchmark_name: return_percentage}. Benchmarks whose
    data could not be fetched are simply omitted so the app can gracefully
    skip them instead of crashing.
    """
    returns = {}
    for name, symbol in BENCHMARK_SYMBOLS.items():
        value = get_benchmark_return(symbol)
        if value is not None:
            returns[name] = value
    return returns


def compare_to_benchmarks(portfolio_return, benchmark_returns):
    """Compare the portfolio return against each available benchmark return."""
    comparison = {}
    for name, benchmark_return in benchmark_returns.items():
        difference = portfolio_return - benchmark_return
        comparison[name] = {
            "return": benchmark_return,
            "difference": difference,
            "outperformed": difference >= 0,
        }
    return comparison


def get_primary_benchmark_return(benchmark_returns):
    """Return the NIFTY50 return, falling back to NIFTY500 then NIFTY NEXT 50."""
    for name in ["NIFTY50", "NIFTY500", "NIFTY NEXT 50"]:
        if name in benchmark_returns:
            return benchmark_returns[name]
    return None


def calculate_portfolio_rating(portfolio_return, primary_benchmark_return):
    """Rate the portfolio by comparing its return to the primary benchmark.

    Returns None if no benchmark data is available.
    """
    if primary_benchmark_return is None:
        return None

    difference = portfolio_return - primary_benchmark_return

    if difference >= 5:
        return "EXCELLENT"
    if difference >= 2:
        return "GOOD"
    if difference >= -2:
        return "AVERAGE"
    if difference >= -5:
        return "BELOW AVERAGE"
    return "NEEDS IMPROVEMENT"


def build_benchmark_remarks(portfolio_return, primary_benchmark_return, diversification_status, concentration_risk):
    """Build a short list of simple, rule based GOOD/WARNING benchmark remarks."""
    if primary_benchmark_return is None:
        return []

    remarks = []
    if portfolio_return >= primary_benchmark_return:
        remarks.append({"type": "GOOD", "message": "Portfolio has consistently outperformed benchmark indices."})
        remarks.append({"type": "GOOD", "message": "Portfolio returns are healthy."})
        if diversification_status == "GOOD":
            remarks.append({"type": "GOOD", "message": "Portfolio diversification is good."})
    else:
        remarks.append({"type": "WARNING", "message": "Portfolio is underperforming benchmark indices."})
        remarks.append({"type": "WARNING", "message": "Portfolio returns are lower than expected."})
        if concentration_risk == "HIGH":
            remarks.append({"type": "WARNING", "message": "Portfolio concentration risk remains high."})

    return remarks


def get_benchmark_analytics(portfolio_return, diversification_status, concentration_risk):
    """Calculate benchmark returns, comparison, rating and remarks for the portfolio.

    Never raises: if no benchmark data is available, returns empty/None fields
    so the app can display "Benchmark data currently unavailable." instead.
    """
    benchmark_returns = get_benchmark_returns()
    comparison = compare_to_benchmarks(portfolio_return, benchmark_returns)
    primary_return = get_primary_benchmark_return(benchmark_returns)

    return {
        "benchmark_returns": benchmark_returns,
        "comparison": comparison,
        "rating": calculate_portfolio_rating(portfolio_return, primary_return),
        "remarks": build_benchmark_remarks(
            portfolio_return, primary_return, diversification_status, concentration_risk
        ),
    }


def calculate_sector_allocation(result_df):
    """Calculate each sector's share of the total current portfolio value.

    Stocks whose sector could not be fetched are grouped under "Unknown" so
    the percentages still always add up to 100%.
    """
    stocks = result_df[result_df["Status"] == "SUCCESS"].copy()
    if stocks.empty:
        return pd.DataFrame(columns=["Sector", "Allocation Percentage"])

    nse_symbols = [to_nse_symbol(symbol) for symbol in stocks["Ticker Symbol"]]
    sector_map = get_sector_map(nse_symbols)
    stocks["Sector"] = [sector_map.get(symbol) or "Unknown" for symbol in nse_symbols]

    total_current_value = stocks["Current Value"].sum()
    sector_totals = stocks.groupby("Sector", as_index=False)["Current Value"].sum()

    if total_current_value == 0:
        sector_totals["Allocation Percentage"] = 0.0
    else:
        sector_totals["Allocation Percentage"] = (
            sector_totals["Current Value"] / total_current_value * 100
        )

    return (
        sector_totals[["Sector", "Allocation Percentage"]]
        .sort_values("Allocation Percentage", ascending=False)
        .reset_index(drop=True)
    )


def get_largest_sector(sector_allocation_df):
    """Return the sector with the largest portfolio allocation, or None if empty."""
    if sector_allocation_df.empty:
        return None

    top_row = sector_allocation_df.loc[sector_allocation_df["Allocation Percentage"].idxmax()]
    return {"sector": top_row["Sector"], "allocation_percentage": top_row["Allocation Percentage"]}


def get_smallest_sector(sector_allocation_df):
    """Return the sector with the smallest portfolio allocation, or None if empty."""
    if sector_allocation_df.empty:
        return None

    bottom_row = sector_allocation_df.loc[sector_allocation_df["Allocation Percentage"].idxmin()]
    return {"sector": bottom_row["Sector"], "allocation_percentage": bottom_row["Allocation Percentage"]}


def calculate_sector_diversification_status(number_of_sectors, largest_sector_percentage):
    """Rate sector diversification as EXCELLENT, GOOD, AVERAGE or POOR."""
    if largest_sector_percentage > 50:
        return "POOR"
    if largest_sector_percentage > 40:
        return "AVERAGE"
    if number_of_sectors >= 4:
        return "EXCELLENT"
    return "GOOD"


def calculate_sector_concentration_risk(largest_sector_percentage):
    """Return "LOW", "MEDIUM" or "HIGH" based on the largest sector allocation."""
    if largest_sector_percentage > 50:
        return "HIGH"
    if largest_sector_percentage > 40:
        return "MEDIUM"
    return "LOW"


def build_sector_remarks(largest_sector, sector_concentration_risk):
    """Build a short list of plain English remarks about sector allocation."""
    if largest_sector is None:
        return []

    if sector_concentration_risk == "HIGH":
        return [
            f"Portfolio is heavily concentrated in {largest_sector['sector']}.",
            "One sector exceeds 50% allocation.",
            "Portfolio diversification can be improved.",
        ]

    return [
        "Portfolio is diversified across sectors.",
        "No significant sector concentration exists.",
        "Sector allocation appears balanced.",
    ]


def get_sector_analytics(result_df):
    """Calculate sector allocation, largest/smallest sector, diversification status,
    concentration risk and remarks. Never raises: an empty or all-unknown portfolio
    simply yields empty/None fields so the app can display fallback messages.
    """
    sector_allocation_df = calculate_sector_allocation(result_df)
    largest_sector = get_largest_sector(sector_allocation_df)
    smallest_sector = get_smallest_sector(sector_allocation_df)
    largest_sector_percentage = largest_sector["allocation_percentage"] if largest_sector else 0
    number_of_sectors = len(sector_allocation_df)

    concentration_risk = calculate_sector_concentration_risk(largest_sector_percentage)

    return {
        "allocation": sector_allocation_df,
        "largest": largest_sector,
        "smallest": smallest_sector,
        "diversification_status": calculate_sector_diversification_status(
            number_of_sectors, largest_sector_percentage
        ),
        "concentration_risk": concentration_risk,
        "remarks": build_sector_remarks(largest_sector, concentration_risk),
    }


def calculate_risk_stock_concentration(highest_allocation):
    """Return "LOW", "MEDIUM" or "HIGH" stock concentration risk for the risk analysis section."""
    if highest_allocation > 50:
        return "HIGH"
    if highest_allocation > 40:
        return "MEDIUM"
    return "LOW"


def calculate_risk_sector_concentration(largest_sector_percentage):
    """Return "LOW", "MEDIUM" or "HIGH" sector concentration risk for the risk analysis section."""
    if largest_sector_percentage > 70:
        return "HIGH"
    if largest_sector_percentage > 50:
        return "MEDIUM"
    return "LOW"


def get_primary_benchmark_comparison(comparison):
    """Return the comparison entry for the primary benchmark, falling back like get_primary_benchmark_return."""
    for name in ["NIFTY50", "NIFTY500", "NIFTY NEXT 50"]:
        if name in comparison:
            return comparison[name]
    return None


def calculate_benchmark_risk(comparison):
    """Rate benchmark risk as LOW/MEDIUM/HIGH based on the primary benchmark comparison.

    Returns None if no benchmark data is available, so callers can skip this
    check gracefully instead of crashing.
    """
    primary = get_primary_benchmark_comparison(comparison)
    if primary is None:
        return None

    difference = primary["difference"]
    if difference >= 2:
        return "LOW"
    if difference >= -2:
        return "MEDIUM"
    return "HIGH"


def calculate_stability_score(number_of_stocks):
    """Rate portfolio stability as EXCELLENT, GOOD, AVERAGE or POOR based on stock count."""
    if number_of_stocks > 15:
        return "EXCELLENT"
    if number_of_stocks > 10:
        return "GOOD"
    if number_of_stocks > 5:
        return "AVERAGE"
    return "POOR"


def calculate_portfolio_risk_score(number_of_stocks, highest_allocation, largest_sector_percentage, benchmark_risk, total_profit_loss):
    """Calculate a simple, deterministic risk score out of 10 (five rules, 2 points each).

    If benchmark data is unavailable (benchmark_risk is None), that rule
    simply awards no points instead of crashing.
    """
    score = 0

    if number_of_stocks > 15:
        score += 2
    if highest_allocation <= 30:
        score += 2
    if largest_sector_percentage <= 35:
        score += 2
    if benchmark_risk == "LOW":
        score += 2
    if total_profit_loss > 0:
        score += 2

    return score


def calculate_risk_indicator(risk_score):
    """Map a risk score out of 10 to a risk indicator label."""
    if risk_score >= 9:
        return "LOW RISK"
    if risk_score >= 7:
        return "MODERATE RISK"
    if risk_score >= 5:
        return "MEDIUM RISK"
    return "HIGH RISK"


def calculate_overall_risk(risk_score):
    """Map a risk score out of 10 to an overall LOW/MEDIUM/HIGH risk label."""
    if risk_score >= 8:
        return "LOW"
    if risk_score >= 4:
        return "MEDIUM"
    return "HIGH"


def build_risk_remarks(stock_concentration_risk, sector_concentration_risk, stability_score, benchmark_risk):
    """Build a short list of simple, rule based remarks describing portfolio risk."""
    remarks = []

    if stock_concentration_risk == "HIGH":
        remarks.append("Portfolio is heavily concentrated.")
    elif stock_concentration_risk == "MEDIUM":
        remarks.append("Portfolio concentration risk is MEDIUM.")
    else:
        remarks.append("Portfolio concentration risk is LOW.")

    if sector_concentration_risk == "HIGH":
        remarks.append("Sector concentration risk is HIGH.")
    elif sector_concentration_risk == "MEDIUM":
        remarks.append("Sector concentration risk is MEDIUM.")
    else:
        remarks.append("Sector diversification is GOOD.")

    if stability_score == "POOR":
        remarks.append("Portfolio stability is a concern due to low stock count.")
    else:
        remarks.append("Portfolio stability appears healthy.")

    if benchmark_risk == "HIGH":
        remarks.append("Benchmark performance remains weak.")
    elif benchmark_risk == "LOW":
        remarks.append("Portfolio is outperforming benchmark indices.")

    return remarks


def get_portfolio_risk_analytics(number_of_stocks, highest_allocation, largest_sector_percentage, total_profit_loss, benchmark_comparison):
    """Calculate the full Portfolio Risk Analysis: risk score, indicator, concentration
    risks, benchmark risk, stability score, overall risk and remarks. Never raises:
    missing benchmark or sector data simply results in fewer points/remarks.
    """
    stock_concentration_risk = calculate_risk_stock_concentration(highest_allocation)
    sector_concentration_risk = calculate_risk_sector_concentration(largest_sector_percentage)
    benchmark_risk = calculate_benchmark_risk(benchmark_comparison)
    stability_score = calculate_stability_score(number_of_stocks)

    risk_score = calculate_portfolio_risk_score(
        number_of_stocks, highest_allocation, largest_sector_percentage, benchmark_risk, total_profit_loss
    )

    return {
        "risk_score": risk_score,
        "risk_indicator": calculate_risk_indicator(risk_score),
        "overall_risk": calculate_overall_risk(risk_score),
        "stock_concentration_risk": stock_concentration_risk,
        "sector_concentration_risk": sector_concentration_risk,
        "benchmark_risk": benchmark_risk,
        "stability_score": stability_score,
        "remarks": build_risk_remarks(
            stock_concentration_risk, sector_concentration_risk, stability_score, benchmark_risk
        ),
    }


def get_portfolio_analytics(result_df):
    """Calculate all portfolio analytics: summary, top/bottom stocks, allocation,
    health score, remarks and profit insights. Expects the DataFrame returned by calculate_portfolio.
    """
    summary = calculate_portfolio_summary(result_df)
    allocation_df = calculate_allocation(result_df)

    highest_allocation = (
        allocation_df["Allocation Percentage"].max() if not allocation_df.empty else 0
    )
    lowest_allocation = (
        allocation_df["Allocation Percentage"].min() if not allocation_df.empty else 0
    )

    health_score = calculate_health_score(
        summary["number_of_stocks"], highest_allocation, summary["total_profit_loss"]
    )
    diversification_status = calculate_diversification_status(
        summary["number_of_stocks"], highest_allocation
    )
    concentration_risk = calculate_concentration_risk(highest_allocation)

    profit_analysis = calculate_profit_analysis(result_df)
    average_return = calculate_average_return(result_df)
    highest_profit_contributor = get_highest_profit_contributor(result_df)
    highest_loss_contributor = get_highest_loss_contributor(result_df)
    profit_distribution = calculate_profit_distribution(result_df)

    valid_stocks = result_df[result_df["Status"] == "SUCCESS"]
    total_profit_amount = valid_stocks.loc[valid_stocks["Profit and Loss"] > 0, "Profit and Loss"].sum()

    insights = build_portfolio_insights(
        profit_analysis, average_return, highest_profit_contributor, total_profit_amount, summary["number_of_stocks"]
    )

    benchmark = get_benchmark_analytics(
        summary["total_profit_percentage"], diversification_status, concentration_risk
    )

    sector = get_sector_analytics(result_df)

    largest_sector_percentage = sector["largest"]["allocation_percentage"] if sector["largest"] else 0
    risk = get_portfolio_risk_analytics(
        summary["number_of_stocks"],
        highest_allocation,
        largest_sector_percentage,
        summary["total_profit_loss"],
        benchmark["comparison"],
    )

    return {
        "summary": summary,
        "top_gainer": get_top_gainer(result_df),
        "top_loser": get_top_loser(result_df),
        "highest_holding": get_highest_holding(allocation_df),
        "lowest_holding": get_lowest_holding(allocation_df),
        "highest_allocation_percentage": highest_allocation,
        "lowest_allocation_percentage": lowest_allocation,
        "allocation": allocation_df,
        "health_score": health_score,
        "health_indicator": calculate_health_indicator(health_score),
        "diversification_status": diversification_status,
        "concentration_risk": concentration_risk,
        "remarks": build_portfolio_remarks(
            summary["number_of_stocks"], diversification_status, concentration_risk, summary["total_profit_loss"]
        ),
        "profit_analysis": profit_analysis,
        "average_return": average_return,
        "highest_profit_contributor": highest_profit_contributor,
        "highest_loss_contributor": highest_loss_contributor,
        "profit_distribution": profit_distribution,
        "insights": insights,
        "benchmark": benchmark,
        "sector": sector,
        "risk": risk,
    }


def build_portfolio_summary(analytics):
    """Combine risk/health/sector/benchmark ratings into one deterministic
    overall summary, with derived strengths/weaknesses/remarks lists.

    Expects the dict returned by get_portfolio_analytics. Used by the AI
    Portfolio Assistant's Portfolio/Summary agents as the only source of
    facts - this function never calls an LLM, it only combines numbers and
    labels that are already calculated elsewhere.
    """
    risk_status = analytics["risk"]["overall_risk"]
    health_status = analytics["health_indicator"]
    sector_status = analytics["sector"]["diversification_status"]
    concentration_risk = analytics["concentration_risk"]

    primary_comparison = get_primary_benchmark_comparison(analytics["benchmark"]["comparison"])
    if primary_comparison is None:
        benchmark_status = "UNAVAILABLE"
    elif primary_comparison["outperformed"]:
        benchmark_status = "OUTPERFORMING"
    else:
        benchmark_status = "UNDERPERFORMING"

    strengths = []
    weaknesses = []

    if risk_status == "LOW":
        strengths.append("Low overall portfolio risk.")
    elif risk_status == "HIGH":
        weaknesses.append("Overall portfolio risk is high.")

    if concentration_risk == "LOW":
        strengths.append("Low concentration risk.")
    elif concentration_risk == "HIGH":
        weaknesses.append("Concentration risk is high.")

    if health_status in ("EXCELLENT", "GOOD"):
        strengths.append("Portfolio health appears strong.")
    elif health_status == "NEEDS IMPROVEMENT":
        weaknesses.append("Portfolio health needs improvement.")

    if sector_status in ("EXCELLENT", "GOOD"):
        strengths.append("Good sector diversification.")
    elif sector_status == "POOR":
        weaknesses.append("Sector diversification is poor.")

    if benchmark_status == "OUTPERFORMING":
        strengths.append("Healthy benchmark performance.")
    elif benchmark_status == "UNDERPERFORMING":
        weaknesses.append("Portfolio is underperforming its benchmark.")

    largest_sector = analytics["sector"]["largest"]
    if largest_sector and largest_sector["allocation_percentage"] > 40:
        weaknesses.append(f"{largest_sector['sector']} remains the largest allocation.")

    remarks = (
        analytics["risk"]["remarks"][:1]
        + analytics["sector"]["remarks"][:1]
        + analytics["benchmark"]["remarks"][:1]
    )

    return {
        "risk": risk_status,
        "health": health_status,
        "benchmark": benchmark_status,
        "sector": sector_status,
        "portfolio_rating": health_status,
        "strengths": strengths or ["No standout strengths identified yet."],
        "weaknesses": weaknesses or ["No significant weaknesses identified."],
        "remarks": [remark for remark in remarks if remark],
    }
