import json
from services.ai.client import AIService


def generate_marketing_opportunities(
    workspace_context: dict,
    seo_summary: dict,
    customer_insights: list[dict],
) -> list[dict]:
    """
    Combines business workspace context, real SEO audit findings, and
    customer call insights into prioritized marketing opportunities.
    """
    system_instruction = (
        "You are a senior growth and SEO strategist. Combine technical SEO findings "
        "with real customer call demand to propose concrete marketing opportunities. "
        "Label any projected business impact as an estimate. Return strict JSON."
    )

    prompt = f"""
Business Workspace:
{json.dumps(workspace_context, indent=2)}

Latest Technical SEO Audit:
{json.dumps(seo_summary, indent=2)}

Aggregated Customer Call Insights:
{json.dumps(customer_insights, indent=2)}

Generate 2 to 4 prioritized, actionable marketing opportunities.
Return JSON in this exact schema:
{{
  "opportunities": [
    {{
      "title": "Clear action title",
      "description": "Why this matters based on both SEO and customer demand",
      "category": "landing_page | technical_seo | faq_content | local_seo",
      "supporting_evidence": {{
        "customer_demand": "Specific call insight evidence",
        "seo_gap": "Specific SEO audit evidence"
      }},
      "suggested_action": "Exact step the marketing team should take",
      "priority": "HIGH | MEDIUM | LOW",
      "confidence_score": 0.85,
      "estimated_value": "Estimate: +15-25% qualified local organic leads",
      "related_keywords": ["keyword 1", "keyword 2"]
    }}
  ]
}}
"""

    top_topic = customer_insights[0]["topic"].replace("_", " ").title() if customer_insights else "Core Services"
    top_location = customer_insights[0].get("location") or "Target Region" if customer_insights else "Target Region"
    top_freq = customer_insights[0].get("frequency", 1) if customer_insights else 1

    mock_response = {
        "opportunities": [
            {
                "title": f"Create a Dedicated {top_topic} Landing Page for {top_location}",
                "description": (
                    f"Call transcripts show recurring demand ({top_freq} inquiries) for {top_topic} "
                    f"in {top_location}, while the latest SEO audit flagged missing metadata and weak internal linking."
                ),
                "category": "landing_page",
                "supporting_evidence": {
                    "customer_demand": f"{top_freq} customer inquiries about {top_topic} in {top_location}",
                    "seo_gap": f"Latest SEO score: {seo_summary.get('score', 'N/A')} with {seo_summary.get('total_issues', 0)} technical issues",
                },
                "suggested_action": (
                    f"Publish a fast, SEO-optimized landing page targeting '{top_topic} in {top_location}' "
                    "with a clear 24/7 response-time FAQ and prominent meta description."
                ),
                "priority": "HIGH",
                "confidence_score": 0.88,
                "estimated_value": "Estimate: +20-30% local search visibility and inbound inquiries",
                "related_keywords": [
                    f"{top_topic.lower()} {top_location.lower()}",
                    f"24/7 {top_topic.lower()}",
                    f"fast {top_topic.lower()} service",
                ],
            }
        ]
    }

    ai = AIService()
    data = ai.generate_json(
        prompt=prompt,
        system_instruction=system_instruction,
        mock_response=mock_response,
    )
    return data.get("opportunities", [])