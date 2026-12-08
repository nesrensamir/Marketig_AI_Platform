import json
from services.ai.client import AIService


def ask_marketing_copilot(
    question: str,
    workspace_context: dict,
    seo_summary: dict,
    customer_insights: list[dict],
    opportunities: list[dict],
) -> dict:
    """
    Answers user marketing questions grounded strictly in workspace context,
    SEO audit data, customer call insights, and open opportunities.
    """
    system_instruction = (
        "You are an AI Marketing Copilot for a SaaS analytics platform. "
        "Answer the user's question concisely using ONLY the provided workspace data, "
        "SEO audit findings, customer call insights, and opportunities. "
        "If data is missing, state that clearly. Return strict JSON."
    )

    prompt = f"""
User Question:
{question}

Workspace Context:
{json.dumps(workspace_context, indent=2)}

Latest SEO Audit:
{json.dumps(seo_summary, indent=2)}

Top Customer Call Insights:
{json.dumps(customer_insights, indent=2)}

Open Marketing Opportunities:
{json.dumps(opportunities, indent=2)}

Return JSON in this exact schema:
{{
  "answer": "Clear, actionable response grounded in the data above",
  "suggested_actions": ["action 1", "action 2"],
  "sources_used": ["seo_audit", "customer_insights", "opportunities"]
}}
"""

    score = seo_summary.get("score", "N/A")
    total_issues = seo_summary.get("total_issues", 0)
    top_topic = (
        customer_insights[0]["topic"].replace("_", " ")
        if customer_insights
        else "your core services"
    )
    top_opp = opportunities[0]["title"] if opportunities else "Run an SEO audit and extract call insights"

    mock_response = {
        "answer": (
            f"Based on your workspace data, your highest-impact focus right now is **{top_opp}**. "
            f"Your latest SEO audit scored **{score}/100** with **{total_issues} technical issues**, "
            f"and customer calls show strong demand around **{top_topic}**."
        ),
        "suggested_actions": [
            f"Resolve critical SEO issues from your latest audit ({total_issues} total flagged).",
            f"Publish and approve content targeting '{top_topic}'.",
        ],
        "sources_used": ["workspace_context", "seo_audit", "customer_insights", "opportunities"],
    }

    ai = AIService()
    return ai.generate_json(
        prompt=prompt,
        system_instruction=system_instruction,
        mock_response=mock_response,
    )