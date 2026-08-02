import json

from datasets.pa_technical.classify import classify_document
from datasets.pa_technical.discovery import AttachmentEvidence, apply_evidence
from datasets.pa_technical.extract import extract_project
from datasets.pa_technical.ocds import filter_tenders
from datasets.pa_technical.schema import ProjectRecord


def test_filter_normalizes_cpv_suffix_and_limits():
    releases = [
        {"ocid": "pv-1", "date": "2021-01-02", "buyer": {"name": "Comune Demo"},
         "tender": {"id": "CIG-DEMO", "description": "FV", "items": [{"classification": {"id": "09331200-0"}}]}},
        {"ocid": "no", "buyer": {"name": "No"}, "tender": {"items": [{"classification": {"id": "09332000-5"}}]}},
    ]
    result = filter_tenders(releases, limit=1, source_url="https://example.invalid/ocds")
    assert len(result) == 1
    assert result[0].cpv == ["09331200"]
    assert result[0].cig == "CIG-DEMO"
    assert result[0].anno == 2021


def test_document_classification_and_extraction_are_explicit():
    assert classify_document("Relazione_tecnica_FV.pdf") == "relazione_tecnica"
    assert classify_document("schema_unifilare.pdf") == "unifilare"
    project = ProjectRecord(id="demo", ente="Comune Demo")
    extract_project(project, [{"filename": "relazione tecnica.pdf", "text": "Impianto 45 kWp, 100 moduli da 450 Wp, 4 stringhe, trifase, BT, CEI 0-21, SPD"}])
    assert project.potenza_kWp == 45
    assert project.n_moduli == 100
    assert project.wp_modulo == 450
    assert project.n_stringhe == 4
    assert project.tensione == "BT"
    assert project.fasi == "tri"
    assert "relazione_tecnica" in project.elaborati
    assert "inverter" in project.missing_fields


def test_attachment_evidence_requires_relation_and_unifilare():
    tender = filter_tenders([{"ocid": "pv-1", "buyer": {}, "tender": {"items": [{"classification": {"id": "09331200-0"}}]}}])[0]
    apply_evidence(tender, AttachmentEvidence("https://ente.example/gara", True, ("relazione_tecnica",)))
    assert tender.attachment_status == "page_found_no_complete_technical_package"
    apply_evidence(tender, AttachmentEvidence("https://ente.example/gara", True, ("relazione_tecnica", "unifilare")))
    assert tender.attachment_status == "complete"
