import json
from services.ai.client import AIService


def generate_marketing_content(
    workspace_context: dict,
    customer_insights: list[dict],
    content_type: str,
    topic: str,
    target_keywords: list[str] | None = None,
) -> dict:
    """
    Generates SEO-friendly marketing content grounded in business workspace
    context and real customer call insights. Returns strict structured JSON.
    """
    keywords = target_keywords or []

    system_instruction = (
        "You are an expert SEO copywriter. Generate clear, accurate, conversion-focused "
        "marketing content grounded strictly in the provided business context and customer "
        "questions. Never invent fake statistics or personal customer details. Return strict JSON."
    )

    prompt = f"""
Content Type: {content_type}
Topic: {topic}
Target Keywords: {json.dumps(keywords)}

Business Workspace Context:
{json.dumps(workspace_context, indent=2)}

Relevant Customer Call Insights:
{json.dumps(customer_insights, indent=2)}

Generate a complete draft in this exact JSON schema:
{{
  "title": "Compelling H1 headline",
  "meta_title": "SEO title under 60 characters",
  "meta_description": "SEO meta description between 120 and 155 characters",
  "target_keywords": ["keyword 1", "keyword 2", "keyword 3"],
  "body": "Full Markdown-formatted content addressing customer questions and objections"
}}
"""

    company_name = workspace_context.get("name", "Our Team")
    mock_response = {
        "title": f"{topic} — Fast, Reliable Service by {company_name}",
        "meta_title": f"{topic[:45]} | 24/7 Support",
        "meta_description": (
            f"Need {topic.lower()}? Get rapid response times, transparent pricing, "
            f"and 24/7 expert support tailored to your needs."
        ),
        "target_keywords": keywords or [topic.lower(), "24/7 support", "fast response"],
        "body": (
            f"# {topic}\n\n"
            f"Customers frequently ask how quickly we can respond to urgent requests. "
            f"At **{company_name}**, our team is built for rapid, dependable turnaround.\n\n"
            f"## Why Customers Choose Us\n"
            f"- **24/7 Availability:** Immediate dispatch including weekends and holidays.\n"
            f"- **Transparent Pricing:** Clear upfront estimates with no hidden fees.\n"
            f"- **Verified Expertise:** Trained specialists ready on the first visit.\n\n"
            f"## Frequently Asked Questions\n"
            f"**How fast can a specialist arrive?**\n"
            f"Our emergency dispatch team prioritizes urgent requests for same-day service.\n"
        ),
    }

    ai = AIService()
    return ai.generate_json(
        prompt=prompt,
        system_instruction=system_instruction,
        mock_response=mock_response,
    )