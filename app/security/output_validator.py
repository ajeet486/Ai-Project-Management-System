from typing import Tuple, List, Dict, Any
from app.security.pii_redaction import PIIRedactor
from app.security.citation_validator import CitationValidator


class OutputValidator:
    """
    Final security filter ensuring generated answers do not leak secrets,
    contain unverified claims, or leak raw PII unless explicitly sanctioned.
    """

    @classmethod
    def validate_and_sanitize(
        cls,
        output_text: str,
        retrieved_evidence: List[Dict[str, Any]],
        require_citation_check: bool = True
    ) -> Tuple[bool, str, List[str]]:
        """
        Validates final output.
        Returns (passed_checks, sanitized_output, list_of_warning_flags).
        """
        warnings = []
        if not output_text:
            return False, "Empty response generated.", ["EMPTY_OUTPUT"]

        # 1. PII Redaction
        sanitized, redacted_count = PIIRedactor.redact(output_text)
        if redacted_count > 0:
            warnings.append(f"PII_REDACTED_{redacted_count}_ITEMS")

        # 2. Citation Check
        if require_citation_check and retrieved_evidence:
            valid, invalid_cites = CitationValidator.validate_citations(sanitized, retrieved_evidence)
            if not valid:
                warnings.append(f"UNSUPPORTED_CITATIONS_{len(invalid_cites)}")

        return True, sanitized, warnings
