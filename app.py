import os

import gradio as gr

from services.excel_service import read_portfolio_excel
from services.portfolio_service import calculate_portfolio


def handle_upload(file):
    if file is None:
        return ""
    return "File uploaded successfully."


def analyze_portfolio(file):
    """Run the full workflow: read the excel file, fetch prices, calculate P&L."""
    empty_outputs = ("", "", "", "", "")

    if file is None:
        return "Please upload an Excel file first.", None, *empty_outputs

    try:
        portfolio_df = read_portfolio_excel(file.name)
    except ValueError as error:
        return str(error), None, *empty_outputs

    result_df, invalid_symbols = calculate_portfolio(portfolio_df)
    total_row = result_df.iloc[-1]

    total_investment = f"₹{total_row['Investment Amount']:,.2f}"
    current_value = f"₹{total_row['Current Value']:,.2f}"
    total_profit = f"₹{total_row['Profit and Loss']:,.2f}"
    profit_percentage = f"{total_row['Profit Percentage']:.2f}%"

    if invalid_symbols:
        invalid_message = "Invalid ticker symbols: " + ", ".join(invalid_symbols)
    else:
        invalid_message = "All ticker symbols were valid."

    return (
        "Analysis complete.",
        result_df,
        total_investment,
        current_value,
        total_profit,
        profit_percentage,
        invalid_message,
    )


with gr.Blocks() as app:
    gr.Markdown("# Portfolio Analysis Service")

    excel_upload = gr.File(label="Upload Excel File", file_types=[".xlsx", ".xls"])
    upload_status = gr.Markdown()
    analyze_button = gr.Button("Analyze Portfolio")

    excel_upload.change(fn=handle_upload, inputs=excel_upload, outputs=upload_status)

    with gr.Row():
        total_investment_box = gr.Textbox(label="Total Investment", interactive=False)
        current_value_box = gr.Textbox(label="Current Value", interactive=False)
        total_profit_box = gr.Textbox(label="Total Profit", interactive=False)
        profit_percentage_box = gr.Textbox(label="Profit Percentage", interactive=False)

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
            invalid_symbols_box,
        ],
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    app.launch(server_name="0.0.0.0", server_port=port)
