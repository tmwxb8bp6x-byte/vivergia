"""Validazione del caso reale ACE Torino, Via Bidone 32."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from .clima import lookup_climate
from .motore import calculate_ape


TARGET_Q_H_ND_KWH = 144_000.0


def _clima_torino():
    return replace(lookup_climate("Milano"), comune="Torino", provincia="TO", zona_climatica="E", gradi_giorno=2617, fonte="ACE Piemonte Via Bidone + DPR 412/1993", stato="VER")


def calculate_torino_case(window_share: float = 0.15, *, include_sensitivity: bool = True) -> dict[str, Any]:
    surface = 1729.44
    glazing = surface * window_share
    opaque = surface - glazing
    volume_gross = 3776.48
    volume_net = volume_gross * 0.8
    # Irradianza stagionale su piano verticale: valori secondari da UNI 10349,
    # da sostituire con il prospetto ufficiale verificato dal termotecnico.
    i_sol = {"N": 100.0, "E": 250.0, "S": 380.0, "W": 250.0}
    result = calculate_ape({
        "id": "ACE-2011-105872-0012",
        "comune": "Torino",
        "superficie_utile_m2": 816.76,
        "volume_m3": volume_net,
        "clima": _clima_torino(),
        "involucro": [
            {"nome": "pareti opache esterne", "area_m2": opaque * 0.80, "U_W_m2K": 1.19, "b_tr": 1.0},
            {"nome": "pavimento verso terreno", "area_m2": opaque * 0.10, "U_W_m2K": 1.19, "b_tr": 0.60},
            {"nome": "copertura/parti verso non riscaldato", "area_m2": opaque * 0.10, "U_W_m2K": 1.19, "b_tr": 0.75},
            {"nome": "serramenti medi reali", "area_m2": glazing, "U_W_m2K": 4.75},
        ],
        "portata_ventilazione_m3_h": 0.3 * volume_net,
        "rendimenti": {"generazione": 0.56, "regolazione": 1, "emissione": 1, "distribuzione": 1},
        "apporti_interni_w": 450.0,
        "I_sol_kwh_m2_by_orientation": i_sol,
        "serramenti": [
            {"nome": "serramenti Nord", "orientamento": "N", "area_m2": glazing * 0.10, "U_W_m2K": 4.75, "g_gl_n": 0.85, "f_w_esposizione": 0.9},
            {"nome": "serramenti Est", "orientamento": "E", "area_m2": glazing * 0.20, "U_W_m2K": 4.75, "g_gl_n": 0.85, "f_w_esposizione": 0.9},
            {"nome": "serramenti Sud", "orientamento": "S", "area_m2": glazing * 0.50, "U_W_m2K": 4.75, "g_gl_n": 0.85, "f_w_esposizione": 0.9},
            {"nome": "serramenti Ovest", "orientamento": "W", "area_m2": glazing * 0.20, "U_W_m2K": 4.75, "g_gl_n": 0.85, "f_w_esposizione": 0.9},
        ],
        "ponti_termici": [{"nome": "ponti termici aggregati preliminari", "psi_W_mK": 0.08, "lunghezza_m": 375.0}],
        "capacita_termica_Wh_m2K": 150.0,
    })
    q_h_nd = result["bilancio"]["Q_H_nd_kWh"]
    return {
        "cartiglio": "bozza DA VALIDARE TERMOTECNICO - il software non firma",
        "fonte": "ACE Regione Piemonte SICEE, cod. 2011 105872 0012",
        "target_pubblicato_kWh": TARGET_Q_H_ND_KWH,
        "window_share": window_share,
        "input_reali": {"superficie_disperdente_m2": surface, "volume_lordo_m3": volume_gross, "volume_netto_assunto_m3": volume_net, "superficie_utile_m2": 816.76, "U_opaco_W_m2K": 1.19, "U_serramento_W_m2K": 4.75, "zona": "E", "gradi_giorno": 2617, "rendimento_globale": 0.56},
        "assunzioni": [
            "Serramenti = 15% della superficie disperdente; sensibilità richiesta dal documento: 12-18%.",
            "Volume netto = 0,8 × volume lordo.",
            "Portata ventilazione = 0,3 vol/h sul volume netto.",
            "Finestrature: 10% N, 20% E, 50% S, 20% W; orientamenti non presenti nell'estratto pubblico, assunzione VER.",
            "I_sol stagionale Torino: tabella secondaria tipo UNI 10349 (N=100, E/W=250, S=380 kWh/m2), VER da confermare sul prospetto ufficiale.",
            "g_gl,n=0,85 vetro singolo, f_telaio=0,80 da UNI/TS; f_w_esposizione=0,90 e F_sh=0,90 sono input provvisori del caso, non default universali.",
            "b_tr=0,60 terreno e 0,75 verso non riscaldato: coefficienti VER; ripartizione superfici assunta.",
            "Ponti termici aggregati psi=0,08 W/mK x 375 m: assunzione preliminare VER, da sostituire con abaco reale.",
            "Capacita termica 150 Wh/m2K: assunzione edificio massivo VER, usata solo per tau=Cm/H.",
        ],
        "q_h_nd_motore_kWh": q_h_nd,
        "scarto_percento": round((q_h_nd - TARGET_Q_H_ND_KWH) / TARGET_Q_H_ND_KWH * 100, 2),
        "range_sensibilita_12_18": {str(share): calculate_torino_case(share, include_sensitivity=False)["q_h_nd_motore_kWh"] for share in (0.12, 0.15, 0.18)} if include_sensitivity else None,
        "esito": "PASS_TARGET_15_PERCENTO" if abs(q_h_nd - TARGET_Q_H_ND_KWH) / TARGET_Q_H_ND_KWH <= 0.15 else "FAIL_TARGET_15_PERCENTO",
        "gap": "Orientamenti, I_sol, b_tr, ponti e capacita termica sono assunzioni VER da sostituire con dati di rilievo; il rendimento 0,56 non modifica Q_H,nd utile, ma solo EP impianto.",
        "bilancio": result["bilancio"],
    }


def write_torino_report(path: str | Path) -> dict[str, Any]:
    result = calculate_torino_case()
    Path(path).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
