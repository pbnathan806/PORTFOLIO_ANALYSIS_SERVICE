import gradio as gr


def handle_upload(file):
    if file is None:
        return ""
    return "File uploaded successfully."


with gr.Blocks() as app:
    gr.Markdown("# Portfolio Analysis Service")

    excel_upload = gr.File(label="Upload Excel File", file_types=[".xlsx", ".xls"])
    upload_status = gr.Markdown()
    analyze_button = gr.Button("Analyze Portfolio")

    excel_upload.change(fn=handle_upload, inputs=excel_upload, outputs=upload_status)


if __name__ == "__main__":
    app.launch()
