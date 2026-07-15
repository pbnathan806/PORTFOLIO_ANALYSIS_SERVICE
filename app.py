import os

import gradio as gr
import plotly.express as px

from services.excel_service import read_portfolio_excel
from services.portfolio_service import calculate_portfolio, get_portfolio_analytics

# Outputs after "upload_status" to return when there is no data to analyze yet.
EMPTY_ANALYTICS_OUTPUTS = (
    None, "", "", "", "", "", "", "", "", "", None,
    "", "", "", "", "", "", "", "",
)


def handle_upload(file):
    if file is None:
        return ""
    return "File uploaded successfully."


def format_gainer_loser(stock):
    """Format a top gainer/loser stock as e.g. "INFY (+28.5%)"."""
    if stock is None:
        return "N/A"
    return f"{stock['symbol']} ({stock['profit_percentage']:+.1f}%)"


def format_holding(stock):
    """Format a highest/lowest holding stock as e.g. "TCS (32%)"."""
    if stock is None:
        return "N/A"
    return f"{stock['symbol']} ({stock['allocation_percentage']:.0f}%)"


def format_remarks(remarks):
    """Format a list of remark strings as a markdown bullet list."""
    return "\n".join(f"- {remark}" for remark in remarks)


def format_percentage(value):
    """Format a numeric percentage as e.g. "32.00%"."""
    return f"{value:.2f}%"


def build_allocation_pie_chart(allocation_df):
    """Build a Plotly pie chart of portfolio allocation.

    Only the top 5 holdings are shown individually; the rest are grouped
    into a single "Others" slice so the chart stays readable.
    """
    if allocation_df.empty:
        return None

    sorted_df = allocation_df.sort_values("Allocation Percentage", ascending=False)
    top_holdings = sorted_df.head(5)
    others_percentage = sorted_df["Allocation Percentage"].iloc[5:].sum()

    labels = top_holdings["Ticker Symbol"].tolist()
    values = top_holdings["Allocation Percentage"].tolist()

    if others_percentage > 0:
        labels.append("Others")
        values.append(others_percentage)

    return px.pie(names=labels, values=values, title="Portfolio Allocation")


def analyze_portfolio(file):
    """Run the full workflow: read the excel file, fetch prices, and calculate all portfolio analytics."""
    if file is None:
        return "Please upload an Excel file first.", *EMPTY_ANALYTICS_OUTPUTS

    try:
        portfolio_df = read_portfolio_excel(file.name)
    except ValueError as error:
        return str(error), *EMPTY_ANALYTICS_OUTPUTS

    result_df, invalid_symbols = calculate_portfolio(portfolio_df)
    analytics = get_portfolio_analytics(result_df)
    summary = analytics["summary"]

    if invalid_symbols:
        invalid_message = "Invalid ticker symbols: " + ", ".join(invalid_symbols)
    else:
        invalid_message = "All ticker symbols were valid."

    return (
        "Analysis complete.",
        result_df,
        f"₹{summary['total_investment']:,.2f}",
        f"₹{summary['current_value']:,.2f}",
        f"₹{summary['total_profit_loss']:,.2f}",
        f"{summary['total_profit_percentage']:.2f}%",
        str(summary["number_of_stocks"]),
        format_gainer_loser(analytics["top_gainer"]),
        format_gainer_loser(analytics["top_loser"]),
        format_holding(analytics["highest_holding"]),
        format_holding(analytics["lowest_holding"]),
        build_allocation_pie_chart(analytics["allocation"]),
        f"{analytics['health_score']}/10",
        analytics["health_indicator"],
        analytics["diversification_status"],
        analytics["concentration_risk"],
        format_percentage(analytics["highest_allocation_percentage"]),
        format_percentage(analytics["lowest_allocation_percentage"]),
        format_remarks(analytics["remarks"]),
        invalid_message,
    )


with gr.Blocks() as app:
    gr.Markdown("# Portfolio Analysis Service")

    excel_upload = gr.File(label="Upload Excel File", file_types=[".xlsx", ".xls"])
    upload_status = gr.Markdown()
    analyze_button = gr.Button("Analyze Portfolio")

    excel_upload.change(fn=handle_upload, inputs=excel_upload, outputs=upload_status)

    gr.Markdown("## Portfolio Summary")
    with gr.Row():
        total_investment_box = gr.Textbox(label="Total Investment", interactive=False)
        current_value_box = gr.Textbox(label="Current Portfolio Value", interactive=False)
        total_profit_box = gr.Textbox(label="Total Profit/Loss", interactive=False)
        profit_percentage_box = gr.Textbox(label="Total Profit Percentage", interactive=False)
        number_of_stocks_box = gr.Textbox(label="Total Number of Stocks", interactive=False)

    gr.Markdown("## Top Movers & Holdings")
    with gr.Row():
        top_gainer_box = gr.Textbox(label="Top Gainer", interactive=False)
        top_loser_box = gr.Textbox(label="Top Loser", interactive=False)
        highest_holding_box = gr.Textbox(label="Highest Holding", interactive=False)
        lowest_holding_box = gr.Textbox(label="Lowest Holding", interactive=False)

    gr.Markdown("## Portfolio Allocation")
    allocation_chart = gr.Plot(label="Portfolio Allocation")

    gr.Markdown("## Portfolio Health")
    with gr.Row():
        health_score_box = gr.Textbox(label="Portfolio Health Score", interactive=False)
        health_indicator_box = gr.Textbox(label="Health Indicator", interactive=False)
        diversification_status_box = gr.Textbox(label="Diversification Status", interactive=False)
        concentration_risk_box = gr.Textbox(label="Concentration Risk", interactive=False)
    with gr.Row():
        highest_holding_pct_box = gr.Textbox(label="Highest Holding Percentage", interactive=False)
        lowest_holding_pct_box = gr.Textbox(label="Lowest Holding Percentage", interactive=False)
    remarks_box = gr.Markdown()

    portfolio_table = gr.Dataframe(label="Portfolio")
    invalid_symbols_box = gr.Markdown()

    analyze_button.click(
        fn=analyze_portfolio,
        inputs=excel_upload,
        outputs=[
            upload_status,
            portfolio_table,
            total_investment_box,
            current_value_box,
            total_profit_box,
            profit_percentage_box,
            number_of_stocks_box,
            top_gainer_box,
            top_loser_box,
            highest_holding_box,
            lowest_holding_box,
            allocation_chart,
            health_score_box,
            health_indicator_box,
            diversification_status_box,
            concentration_risk_box,
            highest_holding_pct_box,
            lowest_holding_pct_box,
            remarks_box,
            invalid_symbols_box,
        ],
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    app.launch(server_name="0.0.0.0", server_port=port)
