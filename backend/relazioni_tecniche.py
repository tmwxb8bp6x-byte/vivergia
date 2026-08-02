"""Generatore v1 della relazione tecnica: struttura completa, contenuto bozza."""
import json
from html import escape
from typing import Any, Dict, List

from . import models
from .audit import audit_event
from .storage import storage


STATO_BOZZA = "bozza - DA VALIDARE PERITO"
FONTE_REALE_DOSSENA = "schemi-tecnici-ingegnere/pdf-da-whatsapp-reali/progetto_Dossena_esempio_1/Relazione_tecnica_FV_00_edited.pdf"

# Indice rilevato dalla relazione Dossena reale (33 pagine).
SEZIONI_REALI_DOSSENA = [
    "1 INTRODUZIONE",
    "2 DATI DI PROGETTO",
    "2.1 DATI DI PROGETTO DI CARATTERE GENERALE",
    "2.2 CRITERI DI SCELTA PROGETTUALE",
    "2.2.1 NORMATIVE DI RIFERIMENTO",
    "2.3 CARATTERISTICHE GENERALI DELL'IMPIANTO",
    "3 SCHEMA ELETTRICO GENERALE",
    "4 CALCOLI E VERIFICHE DI PROGETTO",
    "5 DESCRIZIONE DELLE MISURE DI PROTEZIONE",
    "6 DETTAGLI D'INSTALLAZIONE",
    "7 COMPUTO METRICO",
    "8 SPECIFICHE TECNICHE DEI COMPONENTI PRINCIPALI",
    "9 COMPUTO METRICO ESTIMATIVO",
    "10 QUADRO ECONOMICO",
    "11 PIANO DI MANUTENZIONE",
    "12 ELENCO ELABORATI GRAFICI",
]

SEZIONI_GENERATE = [
    {"codice": "INTRODUZIONE", "titolo": "1 INTRODUZIONE", "contenuto": "Scopo, campo di applicazione e descrizione dell'intervento FV."},
    {"codice": "DATI_PROGETTO", "titolo": "2 DATI DI PROGETTO", "contenuto": "Dati committente, cantiere, edificio, rete e condizioni esterne."},
    {"codice": "DATI_GENERALI", "titolo": "2.1 DATI DI PROGETTO DI CARATTERE GENERALE", "contenuto": "Dati edificio, influenze esterne, rete di collegamento e vincoli."},
    {"codice": "CRITERI_SCELTA", "titolo": "2.2 CRITERI DI SCELTA PROGETTUALE", "contenuto": "Criteri tecnici e funzionali della soluzione: da verificare con il professionista."},
    {"codice": "NORMATIVE", "titolo": "2.2.1 NORMATIVE DI RIFERIMENTO", "contenuto": "CEI 0-21, CEI 64-8, CEI 0-2, DM 37/08 e normativa applicabile: da verificare per anno e connessione."},
    {"codice": "CARATTERISTICHE_IMPIANTO", "titolo": "2.3 CARATTERISTICHE GENERALI DELL'IMPIANTO", "contenuto": "Moduli, inverter, kWp/kW, accumulo e configurazione: dati non disponibili marcati DA COMPLETARE."},
    {"codice": "SCHEMA_CONNESSIONE", "titolo": "3 SCHEMA ELETTRICO GENERALE", "contenuto": "Schema di principio, DSO, POD, punto di consegna, quadri e interfaccia: elaborato da allegare."},
    {"codice": "CALCOLI_VERIFICHE", "titolo": "4 CALCOLI E VERIFICHE DI PROGETTO", "contenuto": "Stringhe, tensioni, portata cavi, corto circuito e cadute di tensione: calcolo esecutivo da validare."},
    {"codice": "PROTEZIONI_SICUREZZA", "titolo": "5 DESCRIZIONE DELLE MISURE DI PROTEZIONE", "contenuto": "Contatti diretti/indiretti, terra, sovratensioni, SPI/DDI, sezionamento e sicurezza lavori."},
    {"codice": "INSTALLAZIONE", "titolo": "6 DETTAGLI D'INSTALLAZIONE", "contenuto": "Posa moduli, inverter, quadri, cavidotti, equipotenziale e prescrizioni di montaggio."},
    {"codice": "COMPUTO_METRICO", "titolo": "7 COMPUTO METRICO", "contenuto": "Componenti, cavi, tubazioni e quantità: da completare con distinta validata."},
    {"codice": "SPECIFICHE_COMPONENTI", "titolo": "8 SPECIFICHE TECNICHE DEI COMPONENTI PRINCIPALI", "contenuto": "Schede tecniche moduli, inverter, protezioni, quadri e dispositivi di interfaccia."},
    {"codice": "COMPUTO_ESTIMATIVO", "titolo": "9 COMPUTO METRICO ESTIMATIVO", "contenuto": "Voci economiche tecniche: non è un'offerta e resta da compilare con dati Blu."},
    {"codice": "QUADRO_ECONOMICO", "titolo": "10 QUADRO ECONOMICO", "contenuto": "Forniture, progettazione, direzione lavori, collaudo e IVA: DA COMPLETARE."},
    {"codice": "MANUTENZIONE", "titolo": "11 PIANO DI MANUTENZIONE", "contenuto": "Verifiche periodiche, moduli, inverter, quadri, protezioni e cavidotti."},
    {"codice": "ELABORATI_GRAFICI", "titolo": "12 ELENCO ELABORATI GRAFICI", "contenuto": "Unifilare, layout, schema stringhe, planimetria e allegati: riferimenti da validare."},
    {"codice": "CONCLUSIONI", "titolo": "CONCLUSIONI", "contenuto": "La relazione è una bozza tecnica; nessuna firma è apposta dal software. Validazione obbligatoria del perito."},
]


def _json(value: str | None) -> Dict[str, Any]:
    try:
        return json.loads(value or "{}")
    except json.JSONDecodeError:
        return {}


def build_relazione(commessa: models.Commessa, data: Dict[str, Any]) -> Dict[str, Any]:
    production = data.get("produzione_annua_kwh")
    details = {
        "denominazione": commessa.denominazione,
        "ubicazione": commessa.ubicazione,
        "potenza_kwp_dc": commessa.potenza_kwp_dc,
        "potenza_kw_ac": commessa.potenza_kw_ac,
        "moduli": _json(commessa.moduli_json),
        "inverter": _json(commessa.inverter_json),
        "connessione": _json(commessa.connessione_json),
        "produzione_annua_kwh": production if production is not None else "DA COMPLETARE",
        "note_perito": data.get("note_perito") or "DA COMPLETARE",
    }
    moduli = details["moduli"]
    inverter = details["inverter"]
    moduli_text = moduli.get("descrizione") or f"{moduli.get('numero', 'DA COMPLETARE')} moduli; modello/potenza da validare"
    inverter_text = inverter.get("descrizione") or f"{inverter.get('numero', 'DA COMPLETARE')} inverter; modello/potenza da validare"
    for section in SEZIONI_GENERATE:
        if section["codice"] == "CARATTERISTICHE_IMPIANTO":
            section["contenuto"] = (
                f"Impianto da {details['potenza_kwp_dc']} kWp DC e {details['potenza_kw_ac']} kW AC. "
                f"Moduli: {moduli_text}. Inverter: {inverter_text}. "
                f"Produzione annua: {details['produzione_annua_kwh']}."
            )
        elif section["codice"] == "NORMATIVE":
            section["contenuto"] = "CEI 0-21; CEI 64-8; CEI 82-25; DM 37/08; CEI 0-2; verificare edizione e applicabilita con il perito."
    generated_titles = [item["titolo"] for item in SEZIONI_GENERATE]
    return {
        "stato": STATO_BOZZA,
        "validazione": "DA VALIDARE PERITO",
        "fonte_confronto": FONTE_REALE_DOSSENA,
        "pagine_fonte_confronto": 33,
        "dati_impianto": details,
        "sezioni": SEZIONI_GENERATE,
        "sezioni_reali_rilevate": SEZIONI_REALI_DOSSENA,
        "sezioni_mancanti_rispetto_al_cardine": [item for item in SEZIONI_REALI_DOSSENA if item not in generated_titles],
    }


def render_pdf(snapshot: Dict[str, Any], path) -> None:
    from weasyprint import HTML
    details = snapshot["dati_impianto"]
    sections = "".join(f"<h2>{escape(item['titolo'])}</h2><p>{escape(item['contenuto'])}</p>" for item in snapshot["sezioni"])
    html = f"""<html><style>body{{font-family:Arial;font-size:12px}}h1{{color:#183b56}}h2{{border-bottom:1px solid #aaa;padding-top:10px}}</style>
    <h1>Relazione tecnica FV - {escape(str(details['denominazione']))}</h1>
    <p><b>{escape(STATO_BOZZA)}</b></p><p>Documento generato dal gestionale. Non sostituisce la firma e la verifica del professionista.</p>
    <p>Potenza DC: {details['potenza_kwp_dc']} kWp | Potenza AC: {details['potenza_kw_ac']} kW | Produzione: {details['produzione_annua_kwh']}</p>
    {sections}</html>"""
    HTML(string=html).write_pdf(str(path))


def persist_relazione(session, commessa: models.Commessa, data: Dict[str, Any], actor_id: int | None = None) -> models.RelazioneTecnica:
    snapshot = build_relazione(commessa, data)
    version = session.query(models.RelazioneTecnica).filter_by(commessa_id=commessa.id).count() + 1
    record = models.RelazioneTecnica(commessa_id=commessa.id, versione=version, stato=STATO_BOZZA, sezioni_json=json.dumps(snapshot, ensure_ascii=False))
    session.add(record)
    session.flush()
    ref = storage.ref_for(record.id, f"relazione-tecnica-{version}.pdf")
    render_pdf(snapshot, storage.path(ref))
    record.pdf_ref = ref
    audit_event(session, "RelazioneTecnica", record.id, "CREA_BOZZA_RELazione_TECNICA", actor_id, {"commessa_id": commessa.id, "stato": STATO_BOZZA})
    return record


def payload(record: models.RelazioneTecnica) -> Dict[str, Any]:
    snapshot = json.loads(record.sezioni_json)
    return {"id": record.id, "commessa_id": record.commessa_id, "versione": record.versione, "stato": record.stato,
            "pdf_ref": record.pdf_ref, "confronto_sezioni": {"reale": snapshot["sezioni_reali_rilevate"], "generata": [item["titolo"] for item in snapshot["sezioni"]], "mancanti": snapshot["sezioni_mancanti_rispetto_al_cardine"]},
            "relazione": snapshot}
