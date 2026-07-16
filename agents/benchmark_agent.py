from services import groq_service


def run(analytics):
    """Explain the portfolio's benchmark comparison in plain English."""
    benchmark = analytics["benchmark"]
    portfolio_return = analytics["summary"]["total_profit_percentage"]

    comparison_lines = "\n".join(
        f"- vs {name}: {data['return']:.2f}% "
        f"({'outperformed' if data['outperformed'] else 'underperformed'} by {abs(data['difference']):.2f}%)"
        for name, data in benchmark["comparison"].items()
    ) or "- Benchmark data currently unavailable"

    if benchmark["remarks"]:
        fallback = f"Your portfolio returned {portfolio_return:.2f}%. " + " ".join(benchmark["remarks"])
    else:
        fallback = "Benchmark data is currently unavailable."

    prompt = (
        "Explain the following benchmark comparison in 2-4 simple sentences:\n"
        f"- Portfolio return: {portfolio_return:.2f}%\n"
        f"{comparison_lines}\n"
        f"- Rating: {benchmark['rating'] or 'N/A'}\n"
        f"- Remarks: {'; '.join(benchmark['remarks'])}"
    )

    return groq_service.explain(prompt) or fallback
