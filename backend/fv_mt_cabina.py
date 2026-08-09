"""Gate FV per connessione MT e cabina, ancorato a Podenzano.

Il gate è una checklist tecnica preliminare: non sostituisce TICA/STMG-STMD,
regolamento di esercizio, collaudo o firma del professionista.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_PATH = ROOT / "dati" / "benchmark_fv_mt_cabina_podenzano.json"
VALIDAZIONE = "BOZZA DA VALIDARE - il software non firma"


def _load_benchmark(path: Path = BENCHMARK_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def gate_mt_cabina_podenzano(input_data: dict[str, Any]) -> dict[str, Any]:
    """Genera la checklist MT/cabina e verifica la coerenza dell'input reale."""
    benchmark = _load_benchmark()
    plant = benchmark["impianto"]
    connection = benchmark["connessione_MT_e_cabine"]
    location = benchmark["localizzazione"]
    procedure = benchmark["iter_autorizzativo"]

    modules = int(input_data["moduli_numero"])
    module_wp = int(input_data["modulo_wp"])
    kwp = float(input_data["potenza_kwp"])
    ac_kw = float(input_data["potenza_ac_kw"])
    calculated_kwp = modules * module_wp / 1000
    dc_ac = calculated_kwp / ac_kw if ac_kw else None

    def matches(value: Any, expected: Any) -> bool:
        return str(value).strip().casefold() == str(expected).strip().casefold()

    checks = {
        "dimensionamento_moduli": {
            "stato": "OK" if abs(calculated_kwp - kwp) < 0.001 and modules == plant["moduli"]["numero"] and module_wp == plant["moduli"]["potenza_wp"] else "VER_DIVERGENZA_INPUT",
            "calcolato_kwp": round(calculated_kwp, 3),
            "input_kwp": kwp,
            "benchmark_kwp": plant["potenza_picco_kwp"],
            "formula": f"{modules} x {module_wp} Wp / 1000",
        },
        "dimensionamento_dc_ac": {
            "stato": "OK" if dc_ac is not None and abs(dc_ac - (plant["potenza_picco_kwp"] / plant["inverter"]["potenza_ac_stimata_kw"])) < 0.01 else "VER_DIVERGENZA_INPUT",
            "rapporto": round(dc_ac, 3) if dc_ac is not None else None,
            "benchmark_rapporto": round(plant["potenza_picco_kwp"] / plant["inverter"]["potenza_ac_stimata_kw"], 3),
        },
        "strutture_tracker": {
            "stato": "OK" if input_data.get("tracker") and int(input_data.get("tracker_tipo_1", 0)) == 370 and int(input_data.get("tracker_tipo_2", 0)) == 34 else "VER_DIVERGENZA_INPUT",
            "benchmark_configurazione": plant["strutture_tracker"]["configurazione"],
        },
        "connessione_mt": {
            "stato": "OK" if matches(input_data.get("connessione"), "MT") and matches(input_data.get("tensione_kv"), "15") else "VER_DIVERGENZA_INPUT",
            "tensione_kv": input_data.get("tensione_kv"),
            "norma": connection["regola_tecnica_connessione"],
        },
        "vincolo_paesaggistico": {
            "stato": "OK" if input_data.get("vincolo_articolo") == "142" else "VER_DIVERGENZA_INPUT",
            "articolo": "art. 142 D.Lgs 42/2004",
            "fonte_benchmark": location["vincolo"],
        },
    }

    def item(codice: str, titolo: str, ente: str, motivazione: str, *, stato: str = "DA_AVVIARE", obbligatoria: bool = True, fonte: str | None = None) -> dict[str, Any]:
        return {
            "codice": codice,
            "titolo": titolo,
            "ente": ente,
            "obbligatoria": obbligatoria,
            "stato": stato,
            "motivazione": motivazione,
            "fonte": fonte or benchmark["meta"]["url_fonte_pubblica"],
            "validazione": VALIDAZIONE,
        }

    checklist = [
        item("PAS_ART6_DLGS28", "PAS ex art. 6 D.Lgs 28/2011", "Comune di Podenzano", "Titolo abilitativo per impianto FV a terra; serve atto comunale di approvazione.", fonte=procedure["atto_approvazione"]),
        item("PAESAGGISTICA_ART142", "Endo-procedimento paesaggistico", "Comune / Soprintendenza", "Area vincolata: verificare autorizzazione paesaggistica ex art. 142 D.Lgs 42/2004.", fonte="Autorizzazione Paesaggistica prot. n. 6201 del 07/06/2024"),
        item("CONNESSIONE_MT_CEI_016", "Connessione MT 15 kV", "e-distribuzione", "Punto di allaccio MT e regola tecnica CEI 0-16.", fonte=connection["regola_tecnica_connessione"]),
        item("DISPOSITIVO_GENERALE_MT", "Dispositivo Generale MT", "e-distribuzione / produttore", "DG all'origine della rete del produttore per protezione, sezionamento e misura.", fonte=connection["cabina_di_consegna"]["dispositivo_generale"]),
        item("CABINA_CONSEGNA_MT", "Cabina di consegna MT a 3 locali", "e-distribuzione", "3 locali distinti: consegna/misura, utente/produttore e trasformazione.", fonte="; ".join(connection["standard_cabine_edistribuzione"])),
        item("TRASFORMATORE_MT_BT", "Trasformatore MT/BT", "Documentazione tecnica", "Presenza prevista; taglia benchmark 2000 kVA, numero unità VER.", fonte=connection["trasformazione"]["nota"]),
        item("LINEA_MT_CONSEGNA", "Linea MT di consegna", "e-distribuzione / produttore", "Linea MT interrata di progetto e tratto esistente indicati nell'atto.", fonte=connection["linea_mt_di_consegna"]),
    ]
    residui = [
        {"codice": "TICA_STMG_STMD", "stato": "VER_DA_CLIENTE", "nota": "Preventivo e documenti di connessione non pubblici."},
        {"codice": "REGOLAMENTO_ESERCIZIO", "stato": "VER_DA_CLIENTE", "nota": "Da acquisire dal cliente/DSO."},
        {"codice": "COLLAUDO_DG", "stato": "VER_DA_CLIENTE", "nota": "Verifica e collaudo non coperti dal benchmark."},
    ]
    return {
        "stato": "BOZZA_DA_VALIDARE",
        "gate": "MT_CABINA_COPERTO_DA_CASO_REALE",
        "check": checks,
        "checklist": checklist,
        "residui_non_bloccanti": residui,
        "input": input_data,
        "benchmark": {
            "id": benchmark["meta"]["id"],
            "fonte": benchmark["meta"]["fonte"],
            "url": benchmark["meta"]["url_fonte_pubblica"],
            "stato": benchmark["meta"]["stato"],
        },
        "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana",
        "cartiglio": VALIDAZIONE,
    }
