"""Gate server-side per il perimetro forfettario.

Valuta condizioni dichiarate e produce stato/bozza. Non firma, non trasmette
e non sostituisce il commercialista.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import models

_CONFIG_PATH = Path(__file__).resolve().parents[1] / "dati" / "forfettario" / "gate_forfettario_2026.json"


def load_gate_config() -> dict[str, Any]:
    return json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))


def classify_forma_giuridica(value: str | None) -> str:
    raw = (value or "").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "libero_professionista": "persona_fisica_libero_professionista",
        "persona_fisica": "persona_fisica_libero_professionista",
        "ditta": "ditta_individuale",
        "snc": "societa_persone",
        "sas": "societa_persone",
        "ss": "societa_persone",
        "srl": "societa_capitali",
        "srls": "societa_capitali",
        "spa": "societa_capitali"
    }
    return aliases.get(raw, raw if raw in load_gate_config()["forma_giuridica"] else "altro")


def evaluate_forfettario_gate(input_data: dict[str, Any]) -> dict[str, Any]:
    config = load_gate_config()
    forma = classify_forma_giuridica(input_data.get("forma_giuridica"))
    forma_rule = config["forma_giuridica"][forma]
    result = {
        "forma_giuridica": forma,
        "forfettario_abilitato": bool(forma_rule["forfettario_ammesse"]),
        "stato": "BOZZA_DA_VALIDARE",
        "zona": "VERDE",
        "human_gate": config["zone"]["VERDE"]["human_gate"],
        "firma_invio": config["zone"]["VERDE"]["firma_invio"],
        "motivi": [],
        "moduli": list(config["zone"]["VERDE"]["moduli"]),
        "invio_reale": False,
        "fonte_config": "dati/forfettario/gate_forfettario_2026.json",
    }
    red_labels = {
        "trasmissione_dichiarazione_per_conto_terzi": "trasmissione dichiarazione per conto terzi",
        "visto_di_conformita": "visto di conformità",
        "consulenza_di_convenienza": "consulenza di convenienza",
        "contenzioso_o_accertamenti": "contenzioso/accertamenti",
    }
    red_motivi = [label for key, label in red_labels.items() if input_data.get(key)]
    if red_motivi:
        result.update({
            "stato": "NON_DISPONIBILE",
            "zona": "ROSSO",
            "forfettario_abilitato": False,
            "human_gate": "NON_APPLICABILE",
            "moduli": [],
            "motivi": red_motivi,
        })
        return result
    if not result["forfettario_abilitato"]:
        result.update({"stato": "DISATTIVATO", "zona": "GIALLO", "moduli": [], "human_gate": "DA_VERIFICARE_COMMERCIALISTA"})
        result["motivi"].append(forma_rule.get("motivo", "forma non eleggibile"))
        return result

    yellow = config["zone"]["GIALLO"]["condizioni"]
    ricavi = float(input_data.get("ricavi", 0) or 0)
    if ricavi > yellow["ricavi_soglia_uscita_immediata_eur"]:
        result["motivi"].append("ricavi oltre 100.000 EUR: uscita immediata con IVA")
    elif ricavi >= yellow["ricavi_soglia_uscita_anno_successivo_eur"]:
        result["motivi"].append("ricavi pari o oltre 85.000 EUR: uscita l'anno successivo")
    if float(input_data.get("spese_personale", 0) or 0) > yellow["spese_personale_soglia_eur"] or input_data.get("dipendenti"):
        result["motivi"].append("spese personale oltre soglia o dipendenti")
    if float(input_data.get("reddito_lavoro_dipendente_pensione", 0) or 0) > yellow["reddito_lavoro_dipendente_pensione_soglia_eur"]:
        result["motivi"].append("reddito da lavoro dipendente/pensione oltre soglia")
    for key, label in (
        ("partecipazioni_societa_persone", "partecipazioni in società di persone"),
        ("controllo_srl_affine", "controllo di SRL affine"),
        ("operazioni_estere", "operazioni estere"),
        ("regimi_speciali_iva", "regime speciale IVA"),
        ("cessioni_prevalenti_immobili_mezzi", "cessioni prevalenti immobili/mezzi"),
        ("non_residenza", "non residenza"),
    ):
        if input_data.get(key):
            result["motivi"].append(label)
    if result["motivi"]:
        result.update({"zona": "GIALLO", "stato": "BLOCCATO", "human_gate": "COMMERCIALISTA_OBBLIGATORIO"})
        result["messaggio"] = config["zone"]["GIALLO"]["messaggio"]
    return result


def evaluate_red_boundary(input_data: dict[str, Any]) -> dict[str, Any]:
    config = load_gate_config()
    red = config["zone"]["ROSSO"]["condizioni"]
    labels = {
        "trasmissione_dichiarazione_per_conto_terzi": "trasmissione dichiarazione per conto terzi",
        "visto_di_conformita": "visto di conformità",
        "consulenza_di_convenienza": "consulenza di convenienza",
        "contenzioso_o_accertamenti": "contenzioso/accertamenti",
    }
    found = [labels[key] for key in red if input_data.get(key)]
    return {"zona": "ROSSO", "stato": "NON_DISPONIBILE", "bloccato": bool(found), "motivi": found, "invio_reale": False}


def aggregated_form_report(session) -> dict[str, Any]:
    counts = {key: 0 for key in load_gate_config()["forma_giuridica"]}
    counts["preferisco_non_dirlo"] = 0
    for user in session.query(models.Utente).all():
        declared = getattr(user, "forma_soggetto_dichiarata", None)
        if not declared:
            counts["preferisco_non_dirlo"] += 1
        else:
            counts[classify_forma_giuridica(declared)] += 1
    return {"stato": "AGGREGATO", "conteggi_per_forma": counts, "dati_personali": False, "fonte": "dichiarazione volontaria onboarding"}
