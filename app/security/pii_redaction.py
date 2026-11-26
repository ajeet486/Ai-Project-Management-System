import re
from typing import Tuple


class PIIRedactor:
    """
    Detects and sanitizes Personally Identifiable Information (PII)
    including email addresses, phone numbers, SSNs, credit card numbers, and API tokens.
    """

    EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
    PHONE_REGEX = re.compile(r"(\+?\d{1,3}[-.\s]?)?(\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}")
    CREDIT_CARD_REGEX = re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b")
    SSN_REGEX = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
    API_KEY_REGEX = re.compile(r"\b(gsk_[a-zA-Z0-9]{20,}|ghp_[a-zA-Z0-9]{36})\b")

    @classmethod
    def redact(cls, text: str, mask_emails: bool = False) -> Tuple[str, int]:
        """
        Redacts sensitive tokens from text.
        Returns (redacted_text, count_of_redactions).
        """
        if not text:
            return "", 0

        redacted = text
        count = 0

        # Redact Credit Cards
        redacted, c_cards = cls.CREDIT_CARD_REGEX.subn("[REDACTED_CREDIT_CARD]", redacted)
        count += c_cards

        # Redact SSNs
        redacted, c_ssn = cls.SSN_REGEX.subn("[REDACTED_SSN]", redacted)
        count += c_ssn

        # Redact Live API keys
        redacted, c_keys = cls.API_KEY_REGEX.subn("[REDACTED_API_KEY]", redacted)
        count += c_keys

        # Redact Phone numbers
        redacted, c_phone = cls.PHONE_REGEX.subn("[REDACTED_PHONE]", redacted)
        count += c_phone

        if mask_emails:
            redacted, c_email = cls.EMAIL_REGEX.subn("[REDACTED_EMAIL]", redacted)
            count += c_email

        return redacted, count
