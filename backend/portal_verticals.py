"""Adapter server-side dei motori esposti dal portale unico.

Il portale visualizza risultati normalizzati; calcoli e dati restano nei motori.
Ogni risultato e' una bozza e conserva fonte/stato per il gate umano.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ape.caso_torino import calculate_torino_case
from edilizia.demo import via_bidone
from edilizia.flusso import FlussoPratica
from pnrr_mur import valida_via_bidone
from edilizia.tessuto_indici import verifica_bologna
from .fv_producibilita import riconcilia_p50, stima_p50
from .pvgis import fetch_pvgis_pvcalc, pontecorvo_inputs, riconcilia_indipendente


ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "dati" / "benchmark_fv_pontecorvo_via064.json"


VERTICALS = {
    "ape": {"label": "APE", "eyebrow": "APE · ENERGIA", "description": "EP, classe e gate DOCET."},
    "edilizia": {"label": "Edilizia", "eyebrow": "EDILIZIA · SCIA/CILA", "description": "Titolo, regole comunali e allegati."},
    "fv": {"label": "FV / Producibilità", "eyebrow": "FV · PRODUCIBILITA'", "description": "Stima P50/P90 e riconciliazione."},
    "pnrr": {"label": "PNRR / MUR", "eyebrow": "PNRR · DM 481/24", "description": "Contributo, checker e allegati."},
}


def _base(vertical: str, *, source: str, status: str, inputs: dict[str, Any], values: list[dict[str, Any]], gates: list[dict[str, Any]], note: str) -> dict[str, Any]:
    return {
        "vertical": vertical,
        "label": VERTICALS[vertical]["label"],
        "cartiglio": "BOZZA DA VALIDARE · Preparato da AI · il software non firma",
        "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana",
        "source": source,
        "status": status,
        "inputs": inputs,
        "values": values,
        "gates": gates,
        "note": note,
    }


def build_vertical_result(vertical: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = payload or {}
    if vertical == "ape":
        result = calculate_torino_case()
        balance = result["bilancio"]
        ep = balance.get("EP_gl_nren_kWh_m2_anno")
        return _base("ape", source=result["fonte"], status="EP_DA_RICONCILIARE_DOCET", inputs=result["input_reali"], values=[
            {"label": "QH,nd", "value": f"{result['q_h_nd_motore_kWh']:,.0f} kWh", "state": result["esito"]},
            {"label": "EPgl,nren", "value": f"{ep if ep is not None else 'N/D'} kWh/m² anno", "state": "DA_RICONCILIARE_DOCET"},
            {"label": "Classe", "value": balance.get("classe", "VER"), "state": "DA_VALIDARE"},
        ], gates=[{"label": "Input pratica", "state": "OK_INPUT_REALE"}, {"label": "Export DOCET", "state": "DA_CLIENTE"}], note="Il calcolo usa il motore APE server-side. L'assoluto resta da riconciliare con export DOCET dello stesso edificio.")
    if vertical == "edilizia":
        comune = str(payload.get("comune") or "Torino")
        if comune.strip().casefold() == "bologna":
            def optional_float(name: str) -> float | None:
                raw = payload.get(name)
                try:
                    return float(raw) if raw not in (None, "") else None
                except (TypeError, ValueError):
                    return None

            tissue = verifica_bologna(
                tessuto=payload.get("tessuto") or None,
                x=optional_float("x"), y=optional_float("y"),
                indice_proposto_mc_mq=optional_float("indice_proposto_mc_mq"),
                altezza_proposta_m=optional_float("altezza_proposta_m"),
            )
            discipline = tissue.get("disciplina") or {}
            comparison = tissue.get("confronto") or {}
            checks = comparison.get("checks", [])
            tissue_gate = tissue.get("gate", "VER")
            return _base("edilizia", source=tissue.get("fonte", "PUG Bologna · endpoint da verificare"), status="BOZZA_DA_VALIDARE", inputs={"comune": comune, "tessuto": tissue.get("tessuto") or payload.get("tessuto") or "VER", "x": payload.get("x"), "y": payload.get("y")}, values=[
                {"label": "Tessuto PUG", "value": tissue.get("tessuto", "VER"), "state": tissue.get("stato", "VER")},
                {"label": "Indice nuova costruzione", "value": f"{discipline.get('indice_nuova_costruzione_mc_mq', 'N/D')} mc/mq", "state": discipline.get("stato", "VER")},
                {"label": "Altezza massima", "value": f"{discipline.get('altezza_max_m', 'N/D')} m", "state": "VER" if discipline.get("altezza_max_m") is None else discipline.get("stato", "VER")},
                {"label": "Confronto progetto", "value": tissue_gate, "state": ", ".join(c["esito"] for c in checks) or tissue_gate},
            ], gates=[{"label": "Tessuto georiferito", "state": tissue.get("stato", "VER")}, {"label": "Indici/altezza", "state": tissue_gate}, {"label": "Fonte PUG Variante 2", "state": discipline.get("stato", "VER")}, {"label": "Firmatari", "state": "DA_ASSOCIARE"}], note="Il layer REST identifica il tessuto. I limiti numerici sono separati e restano VER finche la disciplina PUG Variante 2 non e citata puntualmente.")
        pratica = via_bidone() if comune.lower() == "torino" else via_bidone()
        quadro = FlussoPratica(pratica).genera_regole()
        reg = quadro["regolamento_comunale"]
        return _base("edilizia", source="Via Bidone reale · ruleset comunale versionato", status="BOZZA_DA_VALIDARE", inputs={"comune": comune, "particella": pratica.immobile.particella, "intervento": pratica.intervento.descrizione}, values=[
            {"label": "Titolo proposto", "value": quadro["titolo"].codice, "state": quadro["titolo"].stato},
            {"label": "Controlli comunali", "value": f"{len(reg.get('controlli', []))} controlli", "state": reg.get("stato", "DA_VALIDARE")},
            {"label": "Elaborati", "value": str(len(quadro["elaborati"])), "state": "DA_VALIDARE"},
        ], gates=[{"label": "Regolamento comunale", "state": reg.get("stato", "VER")}, {"label": "Firmatari", "state": "DA_ASSOCIARE"}], note="Il titolo e gli allegati sono proposte del motore; il tecnico conferma titolo, elaborati e firma.")
    if vertical == "fv":
        benchmark = json.loads(BENCHMARK.read_text(encoding="utf-8"))
        impianto = benchmark["impianto"]
        reference = float(benchmark["producibilita_pvsyst"]["energia_iniettata_rete_kwh_anno"])
        kwp = float(payload.get("kwp") or impianto["potenza_picco_kwp"])
        location = pontecorvo_inputs()
        lat = float(location["lat"])
        lon = float(location["lon"])
        try:
            lat = float(payload.get("lat") or location["lat"])
            lon = float(payload.get("lon") or location["lon"])
            pvgis = fetch_pvgis_pvcalc(lat=lat, lon=lon, kwp=kwp, tracker_type=1, system_loss_percent=14.0)
        except (TypeError, ValueError, KeyError):
            pvgis = {"stato": "VER_COORDINATE_MANCANTI"}
        independent = riconcilia_indipendente(pvgis, reference)
        p50_value = independent.get("p50_kwh_anno")
        return _base("fv", source=pvgis.get("fonte", "PVGIS 5.3"), status=independent["stato"], inputs={"kwp": kwp, "sito": benchmark["localizzazione"]["comune"], "lat": lat, "lon": lon, "coordinate_stato": location["stato"], "moduli": impianto["moduli"]["numero"], "modello_modulo": impianto["moduli"]["modello"], "inverter": impianto["inverter"]["numero"], "tracker": True, "azimut_gradi": 0, "system_loss_percent": 14.0}, values=[
            {"label": "Stima P50 PVGIS", "value": f"{p50_value:,.0f} kWh" if p50_value else "N/D", "state": pvgis.get("stato", "VER")},
            {"label": "Benchmark PVsyst", "value": f"{reference:,.0f} kWh", "state": "OK_CASO_REALE_DEPOSITATO"},
            {"label": "Scostamento", "value": f"{independent['scarto_percento']:.2f}%" if independent.get("scarto_percento") is not None else "N/D", "state": independent["stato"]},
        ], gates=[{"label": "PVGIS indipendente", "state": independent["stato"]}, {"label": "Loss-tree", "state": "system_loss=14%"}, {"label": "Etichetta bancabile", "state": "ABILITATA_SOLO_SE_VALIDATO_INDIPENDENTE" if independent["stato"] == "VALIDATO_INDIPENDENTE" else "NON_ABILITATA"}], note="Il P50 usa PVGIS 5.3 e non usa irraggiamento/PR del report PVsyst. Il benchmark entra solo nel confronto; coordinate attuali = centroide comunale VER, da sostituire col sito.")
    if vertical == "pnrr":
        result = valida_via_bidone()
        calc = result["calcolo"]
        return _base("pnrr", source="DM 481/24 · versione avviso datata nel repository", status="BOZZA_DA_VALIDARE", inputs=result["domanda"]["immobile"], values=[
            {"label": "Posti", "value": str(calc["posti"]), "state": "INPUT_REALE"},
            {"label": "Contributo", "value": f"{calc['contributo']:,.2f} EUR", "state": "FORMULA_VERSIONATA"},
            {"label": "TMR", "value": f"{calc['tmr']:,.2f} EUR", "state": calc["tm_stato"]},
        ], gates=[{"label": "Checker standard/vincoli", "state": result["checker"]["stato"]}, {"label": "Checklist allegati", "state": result["gate_invio"]["stato"]}], note="Il cliente resta dichiarante. TM e allegati mancanti restano VER/BLOCCATO finche' non arrivano le fonti.")
    raise ValueError(f"Verticale non supportato: {vertical}")
