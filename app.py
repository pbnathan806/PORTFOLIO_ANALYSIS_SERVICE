import os

import gradio as gr
import plotly.express as px
from dotenv import load_dotenv

load_dotenv()

from graph.workflow import run_assistant
from services.excel_service import read_portfolio_excel
from services.portfolio_service import build_portfolio_summary, calculate_portfolio, get_portfolio_analytics

# Outputs after "upload_status" to return when there is no data to analyze yet.
EMPTY_ANALYTICS_OUTPUTS = (
    None, "", "", "", "", "", "", "", "", "", None,
    "", "", "", "", "", "", "", "",
    "", "", "", "",
    "", "", "",
    "", "",
    "", "", "", "",
    "",
    "", "", "", "",
    "", "", "",
    "", None, "", "", "", "", "",
    "", "", "", "", "", "", "", "",
    "", None,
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


def format_contributor(stock, amount_key):
    """Format a highest profit/loss contributor stock as e.g. "TCS (+₹35,000)" or "LT (-₹12,000)"."""
    if stock is None:
        return "N/A"
    amount = stock[amount_key]
    sign = "+" if amount >= 0 else "-"
    return f"{stock['symbol']} ({sign}₹{abs(amount):,.0f})"


def format_insights(insights):
    """Format a list of {"type", "message"} insights as a markdown bullet list."""
    if not insights:
        return "No insights available."
    return "\n".join(f"- **{insight['type']}**: {insight['message']}" for insight in insights)


def format_benchmark_return(benchmark_returns, name):
    """Format one benchmark's return percentage, or "N/A" if it could not be fetched."""
    if name not in benchmark_returns:
        return "N/A"
    return format_percentage(benchmark_returns[name])


def format_benchmark_performance(comparison):
    """Format outperform/underperform messages for each available benchmark."""
    if not comparison:
        return "Benchmark data currently unavailable."

    lines = []
    for name, data in comparison.items():
        verb = "outperformed" if data["outperformed"] else "underperformed"
        lines.append(f"- Portfolio has {verb} {name} by {abs(data['difference']):.1f}%.")
    return "\n".join(lines)


def format_benchmark_remarks(remarks):
    """Format benchmark remarks as a markdown bullet list, or the unavailable message."""
    if not remarks:
        return "Benchmark data currently unavailable."
    return "\n".join(f"- **{remark['type']}**: {remark['message']}" for remark in remarks)


def format_sector_allocation(sector_allocation_df):
    """Format the sector allocation table as a markdown bullet list, e.g. "- Technology: 35%"."""
    if sector_allocation_df.empty:
        return "Sector information currently unavailable."
    return "\n".join(
        f"- {row['Sector']}: {row['Allocation Percentage']:.0f}%"
        for _, row in sector_allocation_df.iterrows()
    )


def format_sector_holding(sector):
    """Format a largest/smallest sector as e.g. "Technology (35%)"."""
    if sector is None:
        return "N/A"
    return f"{sector['sector']} ({sector['allocation_percentage']:.0f}%)"


def build_sector_pie_chart(sector_allocation_df):
    """Build a simple Plotly pie chart of sector allocation."""
    if sector_allocation_df.empty:
        return None
    return px.pie(sector_allocation_df, names="Sector", values="Allocation Percentage", title="Sector Allocation")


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


def format_risk_value(value):
    """Format a risk field that may be None (data unavailable) as "N/A"."""
    return value if value is not None else "N/A"


def format_portfolio_summary(summary):
    """Format the deterministic portfolio summary (overall rating, strengths,
    weaknesses, remarks) as markdown. Does not require Groq."""
    lines = [f"**Overall Rating:** {summary['portfolio_rating']}", "", "**Portfolio Strengths:**"]
    lines += [f"- {item}" for item in summary["strengths"]]
    lines += ["", "**Portfolio Weaknesses:**"]
    lines += [f"- {item}" for item in summary["weaknesses"]]
    lines += ["", "**Portfolio Remarks:**"]
    lines += [f"- {item}" for item in summary["remarks"]] or ["- No additional remarks."]
    return "\n".join(lines)


def ask_assistant(question, history, analytics):
    """Handle a question from the AI Portfolio Assistant chat box.

    Never raises: any unexpected LangGraph/Groq error falls back to a safe
    message pointing back to the deterministic analytics sections instead
    of crashing the app.
    """
    if not question or not question.strip():
        return history, ""

    history = history + [{"role": "user", "content": question}]

    if analytics is None:
        answer = "Please upload and analyze a portfolio first."
    else:
        try:
            answer = run_assistant(question, analytics)
        except Exception:
            answer = "AI explanation is currently unavailable. Please refer to the analytics sections above."

    history = history + [{"role": "assistant", "content": answer}]
    return history, ""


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
    profit_analysis = analytics["profit_analysis"]
    profit_distribution = analytics["profit_distribution"]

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
        str(profit_analysis["stocks_in_profit"]),
        str(profit_analysis["stocks_in_loss"]),
        str(profit_analysis["stocks_positive_returns"]),
        str(profit_analysis["stocks_negative_returns"]),
        format_gainer_loser(analytics["top_gainer"]),
        format_gainer_loser(analytics["top_loser"]),
        format_percentage(analytics["average_return"]),
        format_contributor(analytics["highest_profit_contributor"], "profit_amount"),
        format_contributor(analytics["highest_loss_contributor"], "loss_amount"),
        str(profit_distribution["above_20"]),
        str(profit_distribution["between_10_20"]),
        str(profit_distribution["between_0_10"]),
        str(profit_distribution["negative"]),
        format_insights(analytics["insights"]),
        format_percentage(summary["total_profit_percentage"]),
        format_benchmark_return(analytics["benchmark"]["benchmark_returns"], "NIFTY50"),
        format_benchmark_return(analytics["benchmark"]["benchmark_returns"], "NIFTY NEXT 50"),
        format_benchmark_return(analytics["benchmark"]["benchmark_returns"], "NIFTY500"),
        format_benchmark_performance(analytics["benchmark"]["comparison"]),
        analytics["benchmark"]["rating"] or "Benchmark data currently unavailable.",
        format_benchmark_remarks(analytics["benchmark"]["remarks"]),
        format_sector_allocation(analytics["sector"]["allocation"]),
        build_sector_pie_chart(analytics["sector"]["allocation"]),
        format_sector_holding(analytics["sector"]["largest"]),
        format_sector_holding(analytics["sector"]["smallest"]),
        analytics["sector"]["diversification_status"],
        analytics["sector"]["concentration_risk"],
        format_remarks(analytics["sector"]["remarks"]) or "Sector information currently unavailable.",
        f"{analytics['risk']['risk_score']}/10",
        analytics["risk"]["risk_indicator"],
        analytics["risk"]["overall_risk"],
        analytics["risk"]["stability_score"],
        analytics["risk"]["stock_concentration_risk"],
        analytics["risk"]["sector_concentration_risk"],
        format_risk_value(analytics["risk"]["benchmark_risk"]),
        format_remarks(analytics["risk"]["remarks"]),
        format_portfolio_summary(build_portfolio_summary(analytics)),
        analytics,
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

    gr.Markdown("## Sector Allocation")
    sector_allocation_box = gr.Markdown()
    sector_chart = gr.Plot(label="Sector Allocation")
    with gr.Row():
        largest_sector_box = gr.Textbox(label="Largest Sector", interactive=False)
        smallest_sector_box = gr.Textbox(label="Smallest Sector", interactive=False)
    with gr.Row():
        sector_diversification_box = gr.Textbox(label="Sector Diversification", interactive=False)
        sector_concentration_box = gr.Textbox(label="Sector Concentration Risk", interactive=False)
    sector_remarks_box = gr.Markdown()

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

    gr.Markdown("## Profit Analysis")
    with gr.Row():
        stocks_in_profit_box = gr.Textbox(label="Stocks in Profit", interactive=False)
        stocks_in_loss_box = gr.Textbox(label="Stocks in Loss", interactive=False)
        positive_returns_box = gr.Textbox(label="Stocks with Positive Returns", interactive=False)
        negative_returns_box = gr.Textbox(label="Stocks with Negative Returns", interactive=False)

    gr.Markdown("## Performance & Contributors")
    with gr.Row():
        best_performing_box = gr.Textbox(label="Best Performing Stock", interactive=False)
        worst_performing_box = gr.Textbox(label="Worst Performing Stock", interactive=False)
        average_return_box = gr.Textbox(label="Average Portfolio Return", interactive=False)
    with gr.Row():
        highest_profit_contributor_box = gr.Textbox(label="Highest Profit Contributor", interactive=False)
        highest_loss_contributor_box = gr.Textbox(label="Highest Loss Contributor", interactive=False)

    gr.Markdown("## Profit Distribution")
    with gr.Row():
        above_20_box = gr.Textbox(label="Above 20% Profit", interactive=False)
        between_10_20_box = gr.Textbox(label="10%-20% Profit", interactive=False)
        between_0_10_box = gr.Textbox(label="0%-10% Profit", interactive=False)
        negative_distribution_box = gr.Textbox(label="Negative Returns", interactive=False)

    gr.Markdown("## Portfolio Insights")
    insights_box = gr.Markdown()

    gr.Markdown("## Benchmark Comparison")
    with gr.Row():
        portfolio_return_bm_box = gr.Textbox(label="Portfolio Return", interactive=False)
        nifty50_box = gr.Textbox(label="NIFTY50 Return", interactive=False)
        nifty_next50_box = gr.Textbox(label="NIFTY NEXT 50 Return", interactive=False)
        nifty500_box = gr.Textbox(label="NIFTY500 Return", interactive=False)
    benchmark_performance_box = gr.Markdown()
    portfolio_rating_box = gr.Textbox(label="Portfolio Rating", interactive=False)
    benchmark_remarks_box = gr.Markdown()

    gr.Markdown("## Portfolio Risk Analysis")
    with gr.Row():
        risk_score_box = gr.Textbox(label="Portfolio Risk Score", interactive=False)
        risk_indicator_box = gr.Textbox(label="Risk Indicator", interactive=False)
        overall_risk_box = gr.Textbox(label="Overall Portfolio Risk", interactive=False)
        stability_score_box = gr.Textbox(label="Portfolio Stability Score", interactive=False)
    with gr.Row():
        risk_stock_concentration_box = gr.Textbox(label="Stock Concentration Risk", interactive=False)
        risk_sector_concentration_box = gr.Textbox(label="Sector Concentration Risk", interactive=False)
        risk_benchmark_box = gr.Textbox(label="Benchmark Risk", interactive=False)
    risk_remarks_box = gr.Markdown()

    gr.Markdown("## Overall Portfolio Summary")
    portfolio_summary_box = gr.Markdown()
    analytics_state = gr.State()

    gr.Markdown("## AI Portfolio Assistant")
    gr.Markdown(
        "Ask questions about your analyzed portfolio, e.g. \"Analyze my portfolio\" or "
        "\"Why is my risk score low?\". This assistant only explains the analytics above - "
        "it never recommends buying, selling, or predicts prices or returns."
    )
    assistant_chatbot = gr.Chatbot(label="AI Portfolio Assistant")
    with gr.Row():
        assistant_question_box = gr.Textbox(
            label="Your question", placeholder="e.g. Explain my portfolio diversification.", scale=4
        )
        assistant_ask_button = gr.Button("Ask", scale=1)

    portfolio_table = gr.Dataframe(label="Portfolio")
    invalid_symbols_box = gr.Markdown()

    assistant_ask_button.click(
        fn=ask_assistant,
        inputs=[assistant_question_box, assistant_chatbot, analytics_state],
        outputs=[assistant_chatbot, assistant_question_box],
    )
    assistant_question_box.submit(
        fn=ask_assistant,
        inputs=[assistant_question_box, assistant_chatbot, analytics_state],
        outputs=[assistant_chatbot, assistant_question_box],
    )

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
            stocks_in_profit_box,
            stocks_in_loss_box,
            positive_returns_box,
            negative_returns_box,
            best_performing_box,
            worst_performing_box,
            average_return_box,
            highest_profit_contributor_box,
            highest_loss_contributor_box,
            above_20_box,
            between_10_20_box,
            between_0_10_box,
            negative_distribution_box,
            insights_box,
            portfolio_return_bm_box,
            nifty50_box,
            nifty_next50_box,
            nifty500_box,
            benchmark_performance_box,
            portfolio_rating_box,
            benchmark_remarks_box,
            sector_allocation_box,
            sector_chart,
            largest_sector_box,
            smallest_sector_box,
            sector_diversification_box,
            sector_concentration_box,
            sector_remarks_box,
            risk_score_box,
            risk_indicator_box,
            overall_risk_box,
            stability_score_box,
            risk_stock_concentration_box,
            risk_sector_concentration_box,
            risk_benchmark_box,
            risk_remarks_box,
            portfolio_summary_box,
            analytics_state,
        ],
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    app.launch(server_name="0.0.0.0", server_port=port)
