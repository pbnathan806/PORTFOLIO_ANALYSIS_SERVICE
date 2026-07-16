RISK_KEYWORDS = ["risk", "concentration", "stability", "volatil"]
HEALTH_KEYWORDS = ["health"]
SECTOR_KEYWORDS = ["sector", "diversif", "allocation"]
BENCHMARK_KEYWORDS = ["benchmark", "nifty", "outperform", "underperform", "index"]


def classify_query(query):
    """Classify a user question into one of five categories using simple
    keyword matching: "risk", "health", "sector", "benchmark", or the
    default "portfolio" (covers analyze/summarize/strengths/weaknesses/
    executive summary and anything else not matched above).
    """
    lowered = query.lower()

    if any(keyword in lowered for keyword in RISK_KEYWORDS):
        return "risk"
    if any(keyword in lowered for keyword in HEALTH_KEYWORDS):
        return "health"
    if any(keyword in lowered for keyword in SECTOR_KEYWORDS):
        return "sector"
    if any(keyword in lowered for keyword in BENCHMARK_KEYWORDS):
        return "benchmark"

    return "portfolio"
