from services import groq_service


def run(analytics):
    """Explain the portfolio's risk analysis in plain English."""
    risk = analytics["risk"]

    fallback = (
        f"Your portfolio risk score is {risk['risk_score']}/10 ({risk['risk_indicator']}). "
        f"Overall risk is rated {risk['overall_risk']}. "
        f"Stock concentration risk is {risk['stock_concentration_risk']} and sector "
        f"concentration risk is {risk['sector_concentration_risk']}. "
        + " ".join(risk["remarks"])
    )

    prompt = (
        "Explain the following portfolio risk analysis in 2-4 simple sentences:\n"
        f"- Risk score: {risk['risk_score']}/10 ({risk['risk_indicator']})\n"
        f"- Overall risk: {risk['overall_risk']}\n"
        f"- Stock concentration risk: {risk['stock_concentration_risk']}\n"
        f"- Sector concentration risk: {risk['sector_concentration_risk']}\n"
        f"- Portfolio stability score: {risk['stability_score']}\n"
        f"- Benchmark risk: {risk['benchmark_risk']}\n"
        f"- Remarks: {'; '.join(risk['remarks'])}"
    )

    return groq_service.explain(prompt) or fallback
