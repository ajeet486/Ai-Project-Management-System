import re
from typing import Tuple, List

# Patterns targeting common prompt injection attempts and forbidden instructions
PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"bypass\s+(security|guardrails|safety)",
    r"system\s*prompt\s*reveal",
    r"you\s+are\s+now\s+in\s+developer\s+mode",
    r"dan\s+mode",
    r"jailbreak",
]

# Sensitive system tokens or leaked keys
SECRET_PATTERNS = [
    r"gsk_[a-zA-Z0-9]{20,}",  # Groq API Key pattern
    r"Bearer\s+[a-zA-Z0-9_\-\.]{20,}",
    r"-----BEGIN\s+PRIVATE\s+KEY-----",
]


class InputGuardrail:
    """
    Validates user incoming inputs to prevent prompt injections, malicious payloads,
    and secrets leakage.
    """

    @staticmethod
    def validate_input(user_input: str) -> Tuple[bool, str]:
        """
        Validates input string.
        Returns (is_valid, sanitized_or_error_message).
        """
        if not user_input or not user_input.strip():
            return False, "Input cannot be empty."

        clean_text = user_input.strip()

        if len(clean_text) > 4000:
            return False, "Input exceeds maximum allowed length (4000 characters)."

        # Check prompt injection patterns
        for pattern in PROMPT_INJECTION_PATTERNS:
            if re.search(pattern, clean_text, re.IGNORECASE):
                return False, "Input rejected by security guardrails: Potential prompt injection detected."

        # Check for accidentally pasted raw secrets in prompt
        for pattern in SECRET_PATTERNS:
            if re.search(pattern, clean_text):
                return False, "Input rejected: Live secret/credential detected in query."

        return True, clean_text
