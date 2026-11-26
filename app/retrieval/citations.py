from typing import List
from app.retrieval.evidence import EvidenceItem


class CitationFormatter:
    """
    Formats collected evidence items into clear markdown citations.
    """

    @staticmethod
    def format_citations_markdown(evidence_list: List[EvidenceItem]) -> str:
        """
        Creates a markdown reference block to append to responses.
        """
        if not evidence_list:
            return ""

        lines = ["\n\n### 📚 Sources & Citations:"]
        for idx, item in enumerate(evidence_list, start=1):
            source_tag = f"[{item.source}: {item.reference_id}]"
            details = []
            for k, v in item.metadata.items():
                if k not in ("source", "id", "reference_id"):
                    details.append(f"{k}: {v}")
            extra_info = f" ({', '.join(details)})" if details else ""
            lines.append(f"{idx}. **{source_tag}** - {item.title}{extra_info}")

        return "\n".join(lines)
