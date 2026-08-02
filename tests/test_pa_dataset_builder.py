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


def test_extraction_does_not_treat_norma_as_module_count():
    project = ProjectRecord(id="ancona")
    extract_project(project, [{"filename": "R7_Relazione-fotovoltaico.pdf", "text": (
        "Potenza totale 4,03 kW Numero totale moduli 13 "
        "Inverter ABB UNO-DM-4.0-TL-PLUS Numero di ingressi MPPT 2 "
        "Modulo FV SUNERG (310W) Caduta di tensione (0,69 %) "
        "Caduta di tensione (0,47 %) CEI 0-21 CEI 64-8"
    )}])
    assert project.n_moduli == 13
    assert project.wp_modulo == 310
    assert project.inverter.marca == "ABB"
    assert project.inverter.n_mppt == 2
    assert 0.69 in project.cadute_v_pct and 0.47 in project.cadute_v_pct


def test_irradiance_is_not_module_power():
    project = ProjectRecord(id="pa")
    extract_project(project, [{"filename": "relazioni.pdf", "text": "Irraggiamento standard 1000 W/m2. Numero totale moduli 189."}])
    assert project.wp_modulo is None
    assert project.n_moduli == 189


def test_fv_scope_excludes_ev_rcmu_and_keeps_fv_differentials():
    project = ProjectRecord(id="sardara")
    extract_project(project, [{"filename": "relazione.pdf", "text": (
        "Colonnina ricarica EV differenziale tipo A CC616 6mA. "
        "Quadro Fotovoltaico CA: protezione fotovoltaico Idn=0,3A Tipo A; "
        "accumulo Idn=0,03A Tipo A. D.Lgs. 81/2008 CEI 0-21 CEI 64-8"
    )}])
    assert project.protezioni.diff_Idn_mA == [300.0, 30.0]
    assert project.norme == ["CEI 0-21", "CEI 64-8"]
    assert project.decreti_legislativi == ["D.Lgs. 81/2008"]
