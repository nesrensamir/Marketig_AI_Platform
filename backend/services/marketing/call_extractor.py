from services.ai.anonymizer import anonymize_text
from services.ai.client import AIService


def extract_insights_from_scripts(scripts: list[str], industry: str = "General") -> list[dict]:
    """
    Anonymizes raw call transcripts and uses AIService to extract
    structured customer demand signals.
    """
    cleaned_scripts = [anonymize_text(s) for s in scripts if s and s.strip()]
    if not cleaned_scripts:
        return []

    numbered_scripts = "\n\n".join(
        f"Call {idx + 1}: {text}" for idx, text in enumerate(cleaned_scripts)
    )

    system_instruction = (
        "You are a customer intelligence analyst. Extract structured marketing insights "
        "from anonymized call center transcripts. Never invent personal data. "
        "Return strict JSON with an 'insights' array."
    )

    prompt = f"""
Industry: {industry}

Analyze the following anonymized customer call transcripts and group recurring themes.
Return JSON in this exact schema:
{{
  "insights": [
    {{
      "intent": "service_inquiry | pricing_question | support_request | complaint",
      "topic": "short_snake_case_topic",
      "location": "city or region if mentioned, else empty string",
      "sentiment": "positive | neutral | negative",
      "frequency": 1,
      "sample_questions": ["question 1"],
      "common_objections": ["objection 1"]
    }}
  ]
}}

Transcripts:
{numbered_scripts}
"""

    mock_response = {
        "insights": [
            {
                "intent": "service_inquiry",
                "topic": "emergency_maintenance",
                "location": "Alexandria",
                "sentiment": "neutral",
                "frequency": max(1, len(cleaned_scripts)),
                "sample_questions": [
                    "Do you offer 24/7 emergency maintenance in Alexandria?",
                    "How fast can a technician arrive for urgent repairs?",
                ],
                "common_objections": [
                    "Worried about slow response time during weekends",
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
    return data.get("insights", [])