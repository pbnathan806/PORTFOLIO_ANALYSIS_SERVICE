from services import groq_service


def run(analytics):
    """Explain the portfolio's health score in plain English."""
    fallback = (
        f"Your portfolio health score is {analytics['health_score']}/10 "
        f"({analytics['health_indicator']}). "
        + " ".join(analytics["remarks"])
    )

    prompt = (
        "Explain the following portfolio health analysis in 2-4 simple sentences:\n"
        f"- Health score: {analytics['health_score']}/10 ({analytics['health_indicator']})\n"
        f"- Diversification status: {analytics['diversification_status']}\n"
        f"- Concentration risk: {analytics['concentration_risk']}\n"
        f"- Remarks: {'; '.join(analytics['remarks'])}"
    )

    return groq_service.explain(prompt) or fallback
