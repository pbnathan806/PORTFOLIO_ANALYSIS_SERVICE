# Project Rules

This is an MVP stock portfolio tracker. These rules apply to every change made to this project.

1. Keep architecture extremely simple.
2. Never use FastAPI.
3. Never use React.
4. Never use databases.
5. Never use Docker.
6. Never use paid APIs.
   - Exception (v4.0): Groq's free-tier API is permitted, but only for
     natural language explanation/summarization of existing deterministic
     analytics. Groq must never calculate metrics, predict prices/returns,
     or give financial advice.
7. Only use these libraries:
   - Gradio
   - Pandas
   - Plotly
   - yfinance
   - langgraph (v4.0, AI Portfolio Assistant workflow only)
   - groq (v4.0, AI Portfolio Assistant explanations only)
   - python-dotenv (v4.0, local development convenience only - loads
     GROQ_API_KEY from a local .env file; never required in production)
8. Never modify unrelated files.
9. Never create unnecessary files.
10. Only change the files explicitly asked.
11. Write beginner friendly code.
12. Keep functions small and readable.
13. Follow PROJECT_RULES.md in every change.
14. The AI Portfolio Assistant must never recommend buying/selling stocks,
    predict prices or returns, suggest target prices, recommend rebalancing,
    or give financial advice. It may only explain existing analytics.
