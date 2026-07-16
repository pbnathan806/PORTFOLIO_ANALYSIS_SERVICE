from services import groq_service
from services.portfolio_service import build_portfolio_summary


def format_fallback(summary):
    """Render the deterministic summary as plain text when Groq is unavailable."""
    lines = [f"Overall Rating: {summary['portfolio_rating']}", "", "Portfolio Strengths:"]
    lines += [f"- {item}" for item in summary["strengths"]]
    lines += ["", "Portfolio Weaknesses:"]
    lines += [f"- {item}" for item in summary["weaknesses"]]
    lines += ["", "Portfolio Remarks:"]
    lines += [f"- {item}" for item in summary["remarks"]] or ["- No additional remarks."]
    return "\n".join(lines)


def run(analytics):
    """Generate a plain English portfolio analysis/summary."""
    summary = build_portfolio_summary(analytics)

    prompt = (
        "Summarize the following portfolio analysis in 2-4 simple sentences, "
        "written for a beginner investor:\n"
        f"- Risk: {summary['risk']}\n"
        f"- Health: {summary['health']}\n"
        f"- Benchmark: {summary['benchmark']}\n"
        f"- Sector diversification: {summary['sector']}\n"
        f"- Overall rating: {summary['portfolio_rating']}\n"
        f"- Strengths: {'; '.join(summary['strengths'])}\n"
        f"- Weaknesses: {'; '.join(summary['weaknesses'])}\n"
        f"- Remarks: {'; '.join(summary['remarks'])}"
    )

    return groq_service.explain(prompt) or format_fallback(summary)
