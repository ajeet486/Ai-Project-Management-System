from typing import List, Dict, Any
from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    """
    Standardized evidence unit retrieved from integrations (Gmail, Notion, Jira).
    """
    source: str = Field(..., description="Source application (e.g., Gmail, Notion, Jira)")
    reference_id: str = Field(..., description="Document, issue, or message ID")
    title: str = Field(..., description="Subject or issue title")
    content_snippet: str = Field(default="", description="Relevant snippet or full body")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional context e.g. author, date, status")


class EvidenceCollector:
    """
    Collects, deduplicates, and structures evidence items from MCP tool results.
    """

    def __init__(self):
        self._items: List[EvidenceItem] = []

    def add_tool_result(self, tool_name: str, service: str, result_data: Any, raw_citations: List[Dict[str, Any]]) -> None:
        """
        Parses raw tool results and citations into structured EvidenceItem records.
        """
        for cite in raw_citations:
            ref_id = str(cite.get("id", cite.get("reference_id", "unknown")))
            title = cite.get("title", cite.get("subject", "Reference"))
            
            # Avoid duplicate citations
            if not any(item.reference_id == ref_id and item.source.lower() == service.lower() for item in self._items):
                item = EvidenceItem(
                    source=service.capitalize(),
                    reference_id=ref_id,
                    title=title,
                    content_snippet=str(result_data)[:300],
                    metadata=cite
                )
                self._items.append(item)

    def get_all(self) -> List[EvidenceItem]:
        return self._items

    def to_citation_list(self) -> List[Dict[str, Any]]:
        return [item.model_dump() for item in self._items]
