import re

EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
PHONE_REGEX = re.compile(r"(\+?\d{1,3}[\s.-]?)?(\(?\d{2,4}\)?[\s.-]?)?\d{3,4}[\s.-]?\d{3,4}")
LONG_ID_REGEX = re.compile(r"\b\d{9,16}\b")


def anonymize_text(text: str) -> str:
    """
    Removes common PII (emails, phone numbers, national/card IDs)
    before sending call transcripts to external AI services.
    """
    if not text:
        return ""

    cleaned = EMAIL_REGEX.sub("[REDACTED_EMAIL]", text)
    cleaned = LONG_ID_REGEX.sub("[REDACTED_ID]", cleaned)
    cleaned = PHONE_REGEX.sub("[REDACTED_PHONE]", cleaned)
    return cleaned.strip()  