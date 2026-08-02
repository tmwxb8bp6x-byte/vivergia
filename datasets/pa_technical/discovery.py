from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .schema import TenderRecord


@dataclass(frozen=True)
class AttachmentEvidence:
    official_page_url: str
    page_found: bool
    technical_documents: tuple[str, ...] = ()
    note: str = ""

    @property
    def status(self) -> str:
        if not self.page_found:
            return "not_found"
        if {"relazione_tecnica", "unifilare"}.issubset(self.technical_documents):
            return "complete"
        return "page_found_no_complete_technical_package"


def apply_evidence(tender: TenderRecord, evidence: AttachmentEvidence | None) -> TenderRecord:
    if evidence is None:
        return tender
    tender.official_page_url = evidence.official_page_url
    tender.attachment_status = evidence.status
    return tender


def summarize_verification(tenders: Iterable[TenderRecord]) -> dict[str, int]:
    records = list(tenders)
    return {
        "inspected": len(records),
        "official_pages_found": sum(bool(item.official_page_url) and item.attachment_status != "not_found" for item in records),
        "complete_technical_packages": sum(item.attachment_status == "complete" for item in records),
    }
