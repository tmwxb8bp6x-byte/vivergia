"""Caso APE completo per esercitare il percorso EP assoluto e la classe.

I valori sono una fixture ingegneristicamente plausibile, non una pratica
depositata. Ogni dato che richiede riscontro normativo resta marcato VER.
"""
from __future__ import annotations

from typing import Any

from .motore import COEFFICIENTI, calculate_ape


def build_reference_building() -> dict[str, Any]:
    """Restituisce un piccolo residenziale Genova con input completi."""
    f_w = float(COEFFICIENTI["f_w"]["esposizione"]["valore_vetro_verticale"])
    return {
        "id": "APE-RIF-GENOVA-COMPLETO",
        "comune": "Genova",
        "destinazione": "E.1 residenziale",
        "epoca": "1991-2005",
        "superficie_utile_m2": 82.0,
        "volume_m3": 246.0,
        "involucro": [
            {"nome": "pareti esterne", "area_m2": 96.0, "b_tr": 1.0, "stratigrafia": [
                {"material": "intonaco", "spessore_mm": 15},
                {"material": "laterizio_forato", "spessore_mm": 300},
                {"material": "eps", "spessore_mm": 80},
                {"material": "intonaco", "spessore_mm": 15},
            ]},
            {"nome": "copertura verso esterno", "area_m2": 82.0, "b_tr": 1.0, "stratigrafia": [
                {"material": "calcestruzzo", "spessore_mm": 200},
                {"material": "eps", "spessore_mm": 120},
            ]},
            {"nome": "pavimento su ambiente non riscaldato", "area_m2": 82.0, "b_tr": 0.6, "stratigrafia": [
                {"material": "calcestruzzo", "spessore_mm": 180},
                {"material": "eps", "spessore_mm": 60},
            ]},
            # La stessa superficie vetrata compare anche nei serramenti sotto
            # per gli apporti solari: qui rappresenta la trasmissione H_tr.
            {"nome": "serramenti doppio vetro", "tipo": "serramento", "tipo_serramento": "doppio_bassoemissivo", "area_m2": 18.0},
        ],
        "serramenti": [
            {"nome": "finestre Nord", "orientamento": "N", "area_m2": 3.0, "g_gl_n": 0.67, "f_frame": 0.8, "f_w_esposizione": f_w, "f_sh": 0.85, "irraggiamento_kwh_m2": 100.0},
            {"nome": "finestre Est", "orientamento": "E", "area_m2": 4.0, "g_gl_n": 0.67, "f_frame": 0.8, "f_w_esposizione": f_w, "f_sh": 0.85, "irraggiamento_kwh_m2": 210.0},
            {"nome": "finestre Sud", "orientamento": "S", "area_m2": 7.0, "g_gl_n": 0.67, "f_frame": 0.8, "f_w_esposizione": f_w, "f_sh": 0.85, "irraggiamento_kwh_m2": 330.0},
            {"nome": "finestre Ovest", "orientamento": "W", "area_m2": 4.0, "g_gl_n": 0.67, "f_frame": 0.8, "f_w_esposizione": f_w, "f_sh": 0.85, "irraggiamento_kwh_m2": 210.0},
        ],
        "ponti_termici": [
            {"nome": "ponti termici involucro", "psi_W_mK": 0.06, "lunghezza_m": 110.0},
        ],
        "ricambi_ora": 0.45,
        "tipo_ventilazione": "naturale",
        "apporti_interni_w": 450.0,
        "capacita_termica_Wh_m2K": 120.0,
        "rendimenti": {"generazione": 0.94, "regolazione": 0.98, "emissione": 0.97, "distribuzione": 0.97},
        "vettore_riscaldamento": "gas",
        # Fixture residenziale completa: ACS e servizi accessori non possono
        # restare implicitamente a zero in una classe di confronto.
        "EP_W_nren": 18.0,
        "EP_C_nren": 10.0,
        "EP_V_nren": 0.0,
        "EP_ill_nren": 5.0,
        "fonte_input": "fixture tecnica interna; non pratica depositata",
        "stato_input": "VER_DA_VALIDARE_TERMOTECNICO",
    }


def calculate_reference_complete() -> dict[str, Any]:
    return calculate_ape(build_reference_building())


if __name__ == "__main__":
    result = calculate_reference_complete()
    print({
        "stato": result["stato"],
        "EP_H_nd": result["bilancio"]["EP_H_nd_kWh_m2_anno"],
        "EP_H_nren": result["bilancio"]["EP_H_nren_kWh_m2_anno"],
        "classe": result["classe"]["classe"],
        "cartiglio": result["cartiglio"],
    })
