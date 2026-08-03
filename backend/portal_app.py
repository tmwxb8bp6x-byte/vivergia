"""Portale unificato Vivergia: thin client, motori server-side, staging locale."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from fastapi import FastAPI
from fastapi.responses import FileResponse

from ape.caso_torino import calculate_torino_case
from edilizia.demo import via_bidone
from edilizia.flusso import FlussoPratica
from pnrr_mur import valida_via_bidone


app = FastAPI(title="Vivergia Portal", version="0.1.0")


def _jsonable(value):
    if isinstance(value, Decimal):
        return float(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "as_dict"):
        return value.as_dict()
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


@app.get("/")
def root():
    return FileResponse("portale.html")


@app.get("/portale.html")
def portal():
    return FileResponse("portale.html")


@app.get("/api/portal/cases/via-bidone")
def via_bidone_case():
    pratica = via_bidone()
    quadro = FlussoPratica(pratica).genera_regole()
    ape = calculate_torino_case()
    pnrr = valida_via_bidone()
    tech = pratica.intervento.dati_tecnici
    return _jsonable({
        "case": {
            "id": pratica.id,
            "label": "Via Bidone · Studentato PNRR",
            "address": pratica.immobile.indirizzo,
            "comune": pratica.immobile.comune,
            "catasto": {"foglio": pratica.immobile.foglio, "particella": pratica.immobile.particella, "subalterno": pratica.immobile.subalterno},
            "source": "pratica reale Via Bidone · dati disponibili nel repository",
        },
        "intake": {
            "status": "INGESTITO_DA_VALIDARE",
            "intervento": pratica.intervento.descrizione,
            "volume_incremento_percento": pratica.intervento.incremento_volume_percento,
            "recupero_sottotetto": pratica.intervento.recupero_sottotetto,
            "surface_m2": pratica.intervento.superfici_m2,
            "technical": tech,
        },
        "motors": {
            "edilizia": {
                "status": "OK_DA_VALIDARE",
                "title": quadro["titolo"].codice,
                "title_label": quadro["titolo"].descrizione,
                "norm": quadro["titolo"].riferimento,
                "documents": len(quadro["elaborati"]),
                "signatories": len([item for item in quadro["firmatari"] if item.richiesto]),
                "cartiglio": quadro["cartiglio"],
            },
            "ape": {
                "status": "EP_DA_RICONCILIARE_DOCET",
                "q_h_nd_kwh": ape["q_h_nd_motore_kWh"],
                "ep_h_nren": ape["bilancio"].get("EP_H_nren_kWh_m2_anno"),
                "deviation_percent": ape["scarto_percento"],
                "ventilation": ape["bilancio"]["ventilazione_dettaglio"],
                "source": "input reale Via Bidone + UNI/TS versionata",
            },
            "pnrr_mur": {
                "status": "OK_DA_VALIDARE",
                "contributo_eur": pnrr["calcolo"]["contributo"],
                "posti": pnrr["calcolo"]["posti"],
                "tmr": pnrr["calcolo"]["tmr"],
                "gate": pnrr["gate_invio"]["stato"],
                "checker": pnrr["checker"]["stato"],
                "catasto": pnrr["domanda"]["immobile"],
            },
            "fv_p50_p90": {"status": "NON_APPLICABILE", "reason": "La commessa Via Bidone non è un impianto FV."},
            "dogane_adm": {"status": "NON_APPLICABILE", "reason": "Nessun impianto/officina FV nella pratica Via Bidone.", "xsd": "EnergiaElettrica_2021.xsd disponibile server-side"},
        },
        "dossier": {
            "status": "BOZZA_DA_VALIDARE",
            "cartiglio": "BOZZA DA VALIDARE TERMOTECNICO - IL SOFTWARE NON FIRMA",
            "items": [
                {"label": "SCIA art. 22 + quadro pratiche", "status": "GENERATO_DA_VALIDARE"},
                {"label": "Allegato energetico", "status": "DA_RICONCILIARE_DOCET"},
                {"label": "Domanda DM 481/24", "status": "OK_DA_VALIDARE"},
                {"label": "Elaborati specialistici", "status": "INSTRADATI_AL_PROFESSIONISTA"},
                {"label": "Fascicolo D8", "status": "BOZZA_DA_VALIDARE"},
            ],
        },
        "timeline": [
            {"label": "Intake ricevuto", "status": "OK"},
            {"label": "Motori eseguiti", "status": "OK_DA_VALIDARE"},
            {"label": "Gate divergenze", "status": "VER"},
            {"label": "Dossier assemblato", "status": "BOZZA_DA_VALIDARE"},
            {"label": "Firma e deposito", "status": "AZIONE_PROFESSIONISTA"},
        ],
        "meta": {"generated_at": datetime.utcnow().isoformat() + "Z", "thin_client": True, "synthetic_staging_only": False, "software_signs": False},
    })
