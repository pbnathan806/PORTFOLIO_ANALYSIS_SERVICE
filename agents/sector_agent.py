from services import groq_service


def run(analytics):
    """Explain the portfolio's sector allocation and diversification in plain English."""
    sector = analytics["sector"]
    largest = sector["largest"]
    smallest = sector["smallest"]

    fallback_parts = [
        f"Sector diversification is rated {sector['diversification_status']} "
        f"with {sector['concentration_risk']} concentration risk."
    ]
    if largest:
        fallback_parts.append(
            f"{largest['sector']} is the largest sector at "
            f"{largest['allocation_percentage']:.0f}% of the portfolio."
        )
    fallback_parts.extend(sector["remarks"])
    fallback = " ".join(fallback_parts)

    allocation_lines = "\n".join(
        f"- {row['Sector']}: {row['Allocation Percentage']:.0f}%"
        for _, row in sector["allocation"].iterrows()
    ) or "- No sector data available"

    prompt = (
        "Explain the following portfolio sector allocation in 2-4 simple sentences:\n"
        f"{allocation_lines}\n"
        f"- Largest sector: {largest['sector'] if largest else 'N/A'}\n"
        f"- Smallest sector: {smallest['sector'] if smallest else 'N/A'}\n"
        f"- Diversification status: {sector['diversification_status']}\n"
        f"- Concentration risk: {sector['concentration_risk']}\n"
        f"- Remarks: {'; '.join(sector['remarks'])}"
    )

    return groq_service.explain(prompt) or fallback
