import re
from typing import List, Dict, Any, Tuple


class CitationValidator:
    """
    Validates that claims generated in the final response are substantiated by
    collected evidence items, checking for proper [Source: ...] or [Citation-X] tags.
    """

    CITATION_PATTERN = re.compile(r"\[(?:Source|Citation|Ref):\s*([^\]]+)\]", re.IGNORECASE)

    @classmethod
    def extract_citations(cls, text: str) -> List[str]:
        """Finds all citation tags referenced in response text."""
        return cls.CITATION_PATTERN.findall(text)

    @classmethod
    def validate_citations(
        cls,
        response_text: str,
        retrieved_evidence: List[Dict[str, Any]]
    ) -> Tuple[bool, List[str]]:
        """
        Verifies if citations mentioned in the text match actual retrieved evidence IDs.
        Returns (is_valid, list_of_missing_or_unsubstantiated_citations).
        """
        referenced_citations = cls.extract_citations(response_text)
        if not referenced_citations:
            # If no tools were called and no evidence existed, that's acceptable for general queries
            if not retrieved_evidence:
                return True, []
            return False, ["No source citations provided despite external information retrieval."]

        # Valid known IDs from retrieved evidence
        valid_evidence_identifiers = set()
        for ev in retrieved_evidence:
            if "id" in ev:
                valid_evidence_identifiers.add(str(ev["id"]).lower())
            if "source" in ev:
                valid_evidence_identifiers.add(str(ev["source"]).lower())

        invalid_citations = []
        for cite in referenced_citations:
            clean_cite = cite.strip().lower()
            # Check if any part matches known identifiers
            matched = any(ident in clean_cite for ident in valid_evidence_identifiers)
            if not matched:
                invalid_citations.append(cite)

        return len(invalid_citations) == 0, invalid_citations
