"""Calcolo preliminare APE su metodo pubblico DM 26/06/2015 + 11300.

Non sostituisce un software certificato o la firma del termotecnico. I
coefficienti semplificati sono sempre esposti con stato VER.
"""
from __future__ import annotations

from math import exp, log
import json
from pathlib import Path
from typing import Any

from .clima import lookup_climate, seasonal_irradiation
from .materiali import stratigraphy_u
from .riferimento import calculate_reference_building


CARTIGLIO = "bozza DA VALIDARE TERMOTECNICO - il software non firma"


def _load_coefficients() -> dict[str, Any]:
    root = Path(__file__).resolve().parents[1] / "dati" / "norme"
    part1 = json.loads((root / "uni-ts-11300-1-2014.json").read_text(encoding="utf-8"))
    part2 = json.loads((root / "uni-ts-11300-2-2019.json").read_text(encoding="utf-8"))
    return {
        "versioni": {"11300-1": part1["versione_dato"], "11300-2": part2["versione_dato"]},
        "aria_Wh_m3K": {"value": 0.34, "stato": "VER", "fonte": "UNI/TS 11300-1:2014; proprieta' aria umida, valore codificato"},
        "eta_utilizzazione_apporti": {"value": 1, "tau_H_0_h": 15, "stato": "VER_FONTE_UNI_TS", "citazione": "UNI/TS 11300-1:2014, §15.1.1, eq. 56, pag. 43"},
        "apporti_interni": part1["coefficienti"]["apporti_interni_residenziale"],
        "apporti_interni_non_residenziale": part1["coefficienti"]["apporti_interni_non_residenziale"],
        "f_w": {"telaio": part1["coefficienti"]["solari"]["frazione_vetrata_telaio"], "esposizione": part1["coefficienti"]["solari"]["fattore_esposizione_F_w"]},
        "f_sh": {"formula": part1["coefficienti"]["solari"]["F_sh_ob"], "stato": "VER_FONTE_UNI_TS", "citazione": part1["coefficienti"]["solari"]["citazione_F_sh_ob"]},
        "ventilazione": part1["coefficienti"]["ventilazione"],
        "durata_stagione_riscaldamento_giorni": part1["coefficienti"]["durata_stagione_riscaldamento_giorni"],
        "parte_2": part2["coefficienti"],
        "fP_nren": {key: {"value": value["valore"], "stato": "VER_FONTE_DM", "citazione": value["citazione"]} for key, value in part1["coefficienti"]["fattori_fP_nren"].items()},
    }


COEFFICIENTI = _load_coefficients()


def _heating_days(building: dict[str, Any], climate_data: dict[str, Any]) -> int:
    zone = str(climate_data.get("zona_climatica", "" )).upper()
    table = COEFFICIENTI.get("durata_stagione_riscaldamento_giorni", {})
    return int(building.get("giorni_stagione_riscaldamento") or table.get(zone, 183))


def _internal_gains_kwh(building: dict[str, Any], area: float, heating_days: int) -> tuple[float, dict[str, Any]]:
    heating_hours = heating_days * 24
    if building.get("apporti_interni_w") is not None:
        watts = float(building["apporti_interni_w"])
        hours = float(building.get("apporti_interni_ore_stagione", heating_hours))
        return watts * hours / 1000, {"metodo": "potenza specifica/input", "Phi_int_W": watts, "ore_stagione": hours, "giorni_stagione": heating_days, "stato": "VER"}
    if building.get("apporti_interni_kwh") is not None:
        if building.get("apporti_interni_periodo") == "STAGIONE_RISCALDAMENTO":
            return float(building["apporti_interni_kwh"]), {"metodo": "input aggregato stagionale", "stato": "VER"}
        annual = float(building["apporti_interni_kwh"])
        return annual * heating_days / 365, {"metodo": "input aggregato annuale ripartito sulla stagione", "ore_stagione": heating_hours, "giorni_stagione": heating_days, "stato": "VER_ASSUNZIONE_PERIODO"}
    destination = str(building.get("destinazione", "")).lower()
    if "scuol" in destination:
        watts = float(COEFFICIENTI["apporti_interni_non_residenziale"]["scuole"]["valore"]) * area
        citation = COEFFICIENTI["apporti_interni_non_residenziale"]["scuole"]["citazione"]
        method = "UNI/TS 11300-1 E.3 scuola"
    elif "uffici" in destination or "ufficio" in destination:
        watts = float(COEFFICIENTI["apporti_interni_non_residenziale"]["uffici"]["valore"]) * area
        citation = COEFFICIENTI["apporti_interni_non_residenziale"]["uffici"]["citazione"]
        method = "UNI/TS 11300-1 E.3 uffici"
    elif "residen" in destination or not destination:
        if area <= 120:
            formula = COEFFICIENTI["apporti_interni"]["fino_a_m2"]
            watts = float(formula["coefficiente_lineare"]) * area - float(formula["coefficiente_quadratico"]) * area**2
        else:
            watts = float(COEFFICIENTI["apporti_interni"]["oltre_m2"]["valore"])
        citation = COEFFICIENTI["apporti_interni"]["fino_a_m2"]["citazione"]
        method = "UNI/TS 11300-1 E.1 residenziale"
    else:
        return 0.0, {"metodo": "profilo non mappato", "stato": "VER_PROFILO_APPORTI_MANCANTE", "citazione": "UNI/TS 11300-1:2014, prospetto E.3, pag. 63"}
    return watts * heating_hours / 1000, {"metodo": method, "Phi_int_W": round(watts, 3), "ore_stagione": heating_hours, "giorni_stagione": heating_days, "stato": "VER_FONTE_UNI_TS", "citazione": citation}


def _ventilation_flow(building: dict[str, Any]) -> tuple[float, dict[str, Any]]:
    volume = float(building.get("volume_m3") or 0)
    explicit = building.get("portata_ventilazione_m3_h")
    explicit_n = building.get("ricambi_ora")
    ventilation_type = str(building.get("tipo_ventilazione", "naturale")).lower()
    has_explicit_input = explicit is not None or explicit_n is not None
    if volume <= 0:
        return float(explicit or 0), {"stato": "VER", "metodo": "portata esplicita", "tipo": ventilation_type}
    if explicit_n is not None:
        requested_n = float(explicit_n)
    elif explicit is not None:
        requested_n = float(explicit) / volume
    else:
        requested_n = 0.5
    # Il minimo tabellare vale solo per ventilazione naturale senza dato reale.
    if has_explicit_input or "vmc" in ventilation_type or "meccan" in ventilation_type:
        effective_n = requested_n
        minimum_applied = False
        method = "input reale esplicito"
    else:
        effective_n = max(requested_n, 0.5)
        minimum_applied = requested_n < 0.5
        method = "minimo UNI/TS per naturale senza input"
    min_n = 0.5
    recovery = float(building.get("eta_vent", building.get("efficienza_recupero_ventilazione", 0.0)) or 0.0)
    recovery = max(0.0, min(1.0, recovery))
    return effective_n * volume, {"ricambi_ora_input": requested_n, "ricambi_ora_applicati": effective_n, "portata_m3_h": effective_n * volume, "minimo_applicato": minimum_applied, "tipo": ventilation_type, "eta_vent": recovery, "fattore_perdite_ventilazione": 1.0 - recovery, "metodo": method, "stato": "VER_FONTE_UNI_TS", "citazione": "UNI/TS 11300-1:2014, prospetti 12-13, pag. 32"}


def _utilization_factor(q_gn: float, q_h_ht: float, h_total: float, building: dict[str, Any]) -> tuple[float, dict[str, Any]]:
    tau_h0 = float(building.get("tau_H_0_h", 15.0))
    a_h0 = float(building.get("a_H_0", 1.0))
    if h_total <= 0:
        return 1.0, {"gamma": 0.0, "tau_h": None, "a": a_h0, "stato": "VER"}
    capacity = building.get("capacita_termica_Wh_K")
    if capacity is None:
        capacity = area_capacity = float(building.get("capacita_termica_Wh_m2K", 100.0)) * float(building["superficie_utile_m2"])
        capacity_source = "stima massa edilizia per superficie - VER"
    else:
        capacity_source = "input termotecnico"
    tau_h = float(capacity) / h_total
    a = a_h0 + tau_h / tau_h0
    gamma = q_gn / q_h_ht if q_h_ht > 0 else 0.0
    if abs(gamma - 1.0) < 1e-12:
        eta = a / (a + 1.0)
    elif gamma <= 0:
        eta = 1.0
    elif gamma > 1.0:
        # Forma equivalente per gamma > 1; evita overflow nei casi CENED
        # con tau molto grande e apporti aggregati di default.
        log_gamma = log(gamma)
        log_den = (a + 1.0) * log_gamma
        eta = 1.0 / gamma if log_den > 700 else (exp(a * log_gamma) - 1.0) / (exp(log_den) - 1.0)
    else:
        eta = (1.0 - gamma**a) / (1.0 - gamma**(a + 1.0))
    return max(0.0, min(1.0, eta)), {"gamma": round(gamma, 6), "capacita_termica_Wh_K": round(float(capacity), 2), "tau_h": round(tau_h, 3), "a": round(a, 3), "a_H_0": a_h0, "tau_H_0_h": tau_h0, "capacita_fonte": capacity_source, "stato": "VER"}


def _u_for(element: dict[str, Any]) -> dict[str, Any]:
    # Un valore inserito nella pratica prevale sul catalogo M6 e resta VER.
    if element.get("U_W_m2K") is not None:
        return {"U_W_m2K": float(element["U_W_m2K"]), "stato": "VER", "origine": "input termotecnico"}
    prodotto = element.get("muratura_certificata")
    if prodotto:
        from ape.coefficienti import record

        value, provenance = record("muratura_certificata.json", str(prodotto))
        if isinstance(value, dict):
            fonte = value.get("fonte", "relazione certificata del produttore")
            stato = value.get("stato", provenance.get("stato", "VER"))
            use_direct_u = str(element.get("muratura_certificata_modalita", "R_MURATURA")).upper() in {
                "U_CON_INTONACO",
                "U_DIRETTA",
            }
            if use_direct_u and value.get("U_con_intonaco_W_m2K") is not None:
                return {
                    "U_W_m2K": float(value["U_con_intonaco_W_m2K"]),
                    "R_muratura_m2K_W": value.get("R_muratura_m2K_W"),
                    "stato": stato,
                    "origine": fonte,
                    "muratura_certificata": str(prodotto),
                    "modalita": "U_CON_INTONACO",
                    "provenienza": provenance,
                }
            if value.get("R_muratura_m2K_W") is not None:
                rsi, rsi_source = record("resistenze_superficiali.json", "Rsi")
                rse, rse_source = record("resistenze_superficiali.json", "Rse")
                rsi_value = float(rsi if rsi is not None else 0.13)
                rse_value = float(rse if rse is not None else 0.04)
                resistance = float(value["R_muratura_m2K_W"]) + rsi_value + rse_value
                return {
                    "U_W_m2K": round(1 / resistance, 4),
                    "R_tot_m2K_W": round(resistance, 6),
                    "R_muratura_m2K_W": float(value["R_muratura_m2K_W"]),
                    "Rsi_m2K_W": rsi_value,
                    "Rse_m2K_W": rse_value,
                    "stato": stato,
                    "origine": fonte,
                    "muratura_certificata": str(prodotto),
                    "modalita": "R_MURATURA_PLUS_RSI_RSE",
                    "provenienza": provenance,
                    "rsi_provenienza": rsi_source,
                    "rse_provenienza": rse_source,
                }
        return {
            "U_W_m2K": None,
            "stato": "VER_FALLBACK_MURATURA_CERTIFICATA_MANCANTE",
            "origine": "codice prodotto non presente nel dataset certificato",
            "muratura_certificata": str(prodotto),
            "provenienza": provenance,
        }
    tipo = element.get("tipo_serramento")
    if tipo:
        from ape.coefficienti import record

        value, provenance = record("u_serramenti.json", str(tipo))
        if isinstance(value, dict) and value.get("U_w_W_m2K") is not None:
            return {
                "U_W_m2K": float(value["U_w_W_m2K"]),
                "stato": value.get("stato", provenance.get("stato", "VER")),
                "origine": value.get("fonte", "UNI EN ISO 10077-1 Annex H"),
                "tipo_serramento": str(tipo),
                "U_g_W_m2K": value.get("U_g"),
                "U_f_W_m2K": value.get("U_f"),
                "provenienza": provenance,
            }
        return {
            "U_W_m2K": None,
            "stato": "VER_FALLBACK_U_SERRAMENTO_MANCANTE",
            "origine": "tipo_serramento non presente nel dataset M6",
            "tipo_serramento": str(tipo),
            "provenienza": provenance,
        }
    return stratigraphy_u(element["stratigrafia"])


def _is_window_transmission_element(element: dict[str, Any]) -> bool:
    """Riconosce una voce serramento nell'involucro, senza inventare dati."""
    kind = str(element.get("tipo", "")).lower()
    name = str(element.get("nome", "")).lower()
    return kind in {"serramento", "finestra", "finestratura"} or any(
        token in name for token in ("serrament", "finestr", "finestra")
    )


def _bridge_for(element: dict[str, Any]) -> dict[str, Any]:
    """Resolve a linear thermal bridge, preferring the versioned ISO dataset."""
    if element.get("psi_W_mK") is not None:
        return {
            "psi_W_mK": float(element["psi_W_mK"]),
            "stato": "VER",
            "origine": "input progettista",
            "sistema_misura": element.get("sistema_misura", "DA SPECIFICARE"),
        }
    tipo = element.get("tipo")
    if tipo:
        from ape.coefficienti import record

        value, provenance = record("psi_ponti_termici.json", str(tipo))
        if isinstance(value, dict) and value.get("psi_e_W_mK") is not None:
            return {
                "psi_W_mK": float(value["psi_e_W_mK"]),
                "stato": value.get("stato", provenance.get("stato", "VER")),
                "origine": "UNI EN ISO 14683 Annex C, psi_e",
                "tipo": str(tipo),
                "sistema_misura": "ESTERNE",
                "provenienza": provenance,
                "nota": "Default ISO 14683 conservativo: accuratezza 0-50% per eccesso; può sovrastimare il ponte.",
            }
        return {
            "psi_W_mK": None,
            "stato": "VER_FALLBACK_PSI_GIUNZIONE_MANCANTE",
            "origine": "codice giunzione non presente nel dataset M6",
            "tipo": str(tipo),
            "sistema_misura": "ESTERNE",
            "provenienza": provenance,
        }
    return {
        "psi_W_mK": None,
        "stato": "VER_FALLBACK_PSI_GIUNZIONE_MANCANTE",
        "origine": "manca tipo giunzione o psi_W_mK esplicito",
        "sistema_misura": "DA SPECIFICARE",
    }


_ORIENT_FW = {"N": "N", "S": "S", "E": "E_O", "O": "E_O", "W": "E_O",
              "ORIZ": "Oriz", "ORIZZONTALE": "Oriz", "H": "Oriz"}


def _vetro_key(window: dict[str, Any]) -> str:
    raw = str(window.get("vetro") or window.get("tipo_serramento") or "").lower()
    if raw.startswith("triplo"):
        return "triplo"
    if raw.startswith("singolo"):
        return "singolo"
    return "doppio"


def _fattore_esposizione(window: dict[str, Any], orientation: str) -> tuple[float | None, dict[str, Any]]:
    """F_w: input di progetto se dichiarato, altrimenti media di stagione M6."""
    esplicito = window.get("f_w_esposizione", window.get("f_w"))
    if esplicito is not None:
        return float(esplicito), {
            "stato": "OK_INPUT_PROGETTO",
            "origine": "F_w dichiarato nel progetto",
            "citazione": "UNI/TS 11300-1:2014, prospetto 20, pag. 39",
        }
    okey = _ORIENT_FW.get(str(window.get("orientamento") or "").upper())
    if okey is None:
        return None, {
            "stato": "VER_F_W_ESPOSIZIONE_MANCANTE",
            "origine": "orientamento non dichiarato/riconosciuto: F_w richiede l'orientamento (prospetto 20)",
        }
    from ape.coefficienti import record

    tabella, prov = record("f_esposizione_ombreggiatura_uni_ts_11300-1.json", "F_w_media_stagione_riscaldamento")
    gkey = _vetro_key(window)
    if isinstance(tabella, dict) and isinstance(tabella.get(gkey), dict) and tabella[gkey].get(okey) is not None:
        return float(tabella[gkey][okey]), {
            "stato": prov.get("stato", "OK_M6"),
            "origine": f"prospetto 20 media stagione ({gkey}/{okey})",
            "citazione": "UNI/TS 11300-1:2014, prospetto 20, pag. 39",
            "dataset": prov.get("dataset"),
        }
    return None, {
        "stato": "VER_F_W_ESPOSIZIONE_MANCANTE",
        "origine": "orientamento/vetro non presente nel dataset M6",
        "dataset": "f_esposizione_ombreggiatura_uni_ts_11300-1.json",
    }


def _class_from_reference(ep_gl_nren: float, ep_ref: float) -> dict[str, Any]:
    if ep_ref <= 0:
        raise ValueError("EP di riferimento deve essere positivo")
    ratio = ep_gl_nren / ep_ref
    bands = ((0.40, "A4"), (0.60, "A3"), (0.80, "A2"), (1.00, "A1"), (1.20, "B"), (1.50, "C"), (2.00, "D"), (2.60, "E"), (3.50, "F"))
    classe = next((name for limit, name in bands if ratio <= limit), "G")
    return {"classe": classe, "ep_ref_kwh_m2_anno": ep_ref, "rapporto": round(ratio, 4), "soglie_stato": "VER", "fonte": "DM 26/06/2015 App. A; verificare con software regionale"}


def calculate_ape(building: dict[str, Any]) -> dict[str, Any]:
    area = float(building["superficie_utile_m2"])
    if area <= 0:
        raise ValueError("superficie_utile_m2 deve essere positiva")
    climate = building.get("clima") or lookup_climate(str(building["comune"]))
    climate_data = climate.as_dict() if hasattr(climate, "as_dict") else climate
    envelope = building["involucro"]
    warnings: list[dict[str, Any]] = []
    if building.get("serramenti") and not any(_is_window_transmission_element(item) for item in envelope):
        warnings.append({
            "codice": "FINES_TRE_SENZA_TRASMISSIONE",
            "messaggio": "Finestre usate per gli apporti solari senza relativa trasmissione nell'involucro.",
            "stato": "VER_AVVISO",
            "fonte": "UNI EN ISO 10077-1; input involucro incompleto da verificare",
        })
    h_tr = 0.0
    envelope_details = []
    envelope_input_incomplete = False
    if building.get("yie_w_m2k") is not None:
        yie = float(building["yie_w_m2k"])
        h_tr = yie * area
        envelope_details.append({"nome": "involucro aggregato YIE", "area_m2": area, "YIE_W_m2K": yie, "H_W_K": round(h_tr, 3), "stato": "VER", "note": "YIE reale APE; scomposizione U non pubblicata."})
    else:
        for element in envelope:
            u = _u_for(element)
            if u.get("U_W_m2K") is None:
                envelope_input_incomplete = True
                warnings.append({
                    "codice": "U_SERRAMENTO_MANCANTE",
                    "messaggio": f"U serramento non disponibile per tipo {u.get('tipo_serramento')!r}; completare con fonte tecnica.",
                    "stato": "VER_AVVISO",
                    "provenienza": u.get("provenienza"),
                })
                envelope_details.append({"nome": element["nome"], "area_m2": element["area_m2"], "U": u, "H_W_K": None})
                continue
            h = u["U_W_m2K"] * float(element["area_m2"]) * float(element.get("b_tr", 1.0))
            h_tr += h
            envelope_details.append({"nome": element["nome"], "area_m2": element["area_m2"], "U": u, "H_W_K": round(h, 3)})
    h_ponte = 0.0
    bridge_input_incomplete = False
    bridge_details = []
    for item in building.get("ponti_termici", []):
        psi = _bridge_for(item)
        length = float(item.get("lunghezza_m", 0))
        contribution = None if psi.get("psi_W_mK") is None else length * psi["psi_W_mK"]
        if contribution is None:
            bridge_input_incomplete = True
            warnings.append({
                "codice": "PSI_GIUNZIONE_MANCANTE",
                "messaggio": f"Psi non disponibile per giunzione {psi.get('tipo')!r}; completare con fonte tecnica.",
                "stato": "VER_AVVISO",
                "provenienza": psi.get("provenienza"),
            })
        else:
            h_ponte += contribution
        bridge_details.append({"tipo": item.get("tipo"), "lunghezza_m": length, "psi": psi, "H_W_K": contribution})
    h_tr += h_ponte
    q_ve, ventilation_details = _ventilation_flow(building)
    h_ve = COEFFICIENTI["aria_Wh_m3K"]["value"] * q_ve * float(ventilation_details.get("fattore_perdite_ventilazione", 1.0))
    # I gradi-giorno incorporano gia' il Delta-T climatico: non si deve
    # moltiplicare per (theta_int - theta_ext) ne' dividerli per 20 K.
    q_h_ht = (h_tr + h_ve) * float(climate.gradi_giorno if hasattr(climate, "gradi_giorno") else climate_data["gradi_giorno"]) * 24 / 1000
    heating_days = _heating_days(building, climate_data)
    q_internal, internal_details = _internal_gains_kwh(building, area, heating_days)
    q_solar = 0.0
    solar_details = []
    solar_data_incomplete = False
    for window in building.get("serramenti", []):
        area_w = float(window.get("area_m2", 0))
        g_gl = float(window.get("g_gl_n", window.get("g_gl", 0.65)))
        f_frame = float(window.get("f_frame", COEFFICIENTI["f_w"]["telaio"]["valore"]))
        orientation = str(window.get("orientamento", "S")).upper()
        f_w, f_w_provenance = _fattore_esposizione(window, orientation)
        f_sh = float(window.get("f_sh", 1.0))
        irradiation = window.get("irraggiamento_kwh_m2")
        irradiation_period = window.get("irraggiamento_periodo", "STAGIONE_RISCALDAMENTO" if irradiation is not None else None)
        irradiation_provenance = {"stato": "VER", "origine": "input termotecnico"} if irradiation is not None else None
        if irradiation is None:
            official = seasonal_irradiation(str(building["comune"]), orientation, climate=climate)
            irradiation = official.get("irraggiamento_kwh_m2")
            irradiation_provenance = official
            if irradiation is not None:
                irradiation_period = "STAGIONE_RISCALDAMENTO_UNI10349_APP_C"
        if irradiation is None:
            solar_data_incomplete = True
            irradiation_period = "STAGIONE_RISCALDAMENTO_NON_DISPONIBILE"
        contribution = area_w * g_gl * f_frame * f_w * f_sh * float(irradiation) if f_w is not None and irradiation is not None else 0.0
        q_solar += contribution
        solar_details.append({"orientamento": window.get("orientamento"), "area_m2": area_w, "I_sol_kWh_m2": None if irradiation is None else float(irradiation), "I_sol_periodo": irradiation_period, "g_gl_n": g_gl, "f_telaio": f_frame, "f_w_esposizione": f_w, "f_w_provenienza": f_w_provenance, "f_sh": f_sh, "Q_sol_kWh": round(contribution, 2), "stato": f_w_provenance["stato"] if f_w is not None else "VER_F_W_ESPOSIZIONE_MANCANTE", "irraggiamento_provenienza": irradiation_provenance, "citazione": "F_w: UNI/TS 11300-1:2014 prosp.20 pag.39; I_sol: UNI 10349-1:2016 App.C; stagione DPR 412/1993"})
    q_gn = q_internal + q_solar
    eta, eta_details = _utilization_factor(q_gn, q_h_ht, h_tr + h_ve, building)
    q_h_nd = max(0.0, q_h_ht - eta * q_gn)
    solar_input_incomplete = not building.get("serramenti") or any(item["f_w_esposizione"] is None for item in solar_details)
    solar_input_incomplete = solar_input_incomplete or solar_data_incomplete
    eff = building.get("rendimenti", {})
    eta_h = float(eff.get("generazione", 0.92)) * float(eff.get("regolazione", 0.98)) * float(eff.get("emissione", 0.95)) * float(eff.get("distribuzione", 0.95))
    if eta_h <= 0:
        raise ValueError("rendimenti impianto devono essere positivi")
    vettore = str(building.get("vettore_riscaldamento", "gas")).lower()
    fp = float(building.get("fP_nren", COEFFICIENTI["fP_nren"].get(vettore, COEFFICIENTI["fP_nren"]["gas"])["value"]))
    ep_h = q_h_nd / eta_h * fp / area
    services = {"H": round(ep_h, 3), "W": round(float(building.get("EP_W_nren") or 0), 3), "C": round(float(building.get("EP_C_nren") or 0), 3), "V": round(float(building.get("EP_V_nren") or 0), 3), "ill": round(float(building.get("EP_ill_nren") or 0), 3)}
    ep_gl = round(sum(services.values()), 3)
    reference = calculate_reference_building(building, climate_data)
    if solar_input_incomplete or envelope_input_incomplete or bridge_input_incomplete:
        calculation_status = "EP_NON_CALCOLABILE_VER"
        reasons = []
        if solar_input_incomplete:
            if any(item["f_w_esposizione"] is None for item in solar_details):
                reasons.append("manca F_w di esposizione da prospetto 20")
            if solar_data_incomplete:
                reasons.append("manca irraggiamento M6 per provincia/orientamento")
        if envelope_input_incomplete:
            reasons.append("manca U di uno o più elementi dell'involucro")
        if bridge_input_incomplete:
            reasons.append("manca psi di uno o più ponti termici")
        classification = {"classe": None, "stato": calculation_status, "motivo": "; ".join(reasons) + "; nessun dato mancante stimato in silenzio."}
        services["H"] = None
        ep_gl = None
    else:
        calculation_status = "BOZZA"
        classification = _class_from_reference(ep_gl, float(reference["EP_gl_nren_rif_kWh_m2_anno"]))
    return {"cartiglio": CARTIGLIO, "stato": calculation_status, "avvisi": warnings, "edificio": {"comune": building["comune"], "superficie_utile_m2": area}, "clima": climate_data, "involucro": envelope_details, "coefficienti": COEFFICIENTI, "bilancio": {"H_tr_W_K": round(h_tr, 3), "H_ponte_termico_W_K": round(h_ponte, 3), "ponti_termici_dettaglio": bridge_details, "H_ve_W_K": round(h_ve, 3), "giorni_stagione_riscaldamento": heating_days, "ventilazione_dettaglio": ventilation_details, "Q_H_ht_kWh": round(q_h_ht, 2), "Q_int_kWh": round(q_internal, 2), "Q_int_dettaglio": internal_details, "Q_sol_kWh": round(q_solar, 2), "Q_sol_dettaglio": solar_details, "Q_gn_kWh": round(q_gn, 2), "eta_H_gn": round(eta, 6), "eta_H_gn_dettaglio": eta_details, "Q_H_nd_kWh": round(q_h_nd, 2), "EP_H_nd_kWh_m2_anno": None if solar_input_incomplete or envelope_input_incomplete or bridge_input_incomplete else round(q_h_nd / area, 3), "EP_H_nren_kWh_m2_anno": None if solar_input_incomplete or envelope_input_incomplete or bridge_input_incomplete else round(ep_h, 3), "eta_generazione_regolazione_emissione_distribuzione": round(eta_h, 5)}, "servizi_EP_gl_nren": services, "EP_gl_nren_kWh_m2_anno": ep_gl, "edificio_riferimento": reference, "classe": classification, "validazione_docet": {"stato": "NON ESEGUITA", "motivo": "Serve export DOCET dello stesso edificio; nessun risultato DOCET inventato."}}


def validate_against_docet(result: dict[str, Any], reference: dict[str, Any] | None, tolerance: float = 0.10) -> dict[str, Any]:
    """Compare an imported DOCET result; does not fabricate a reference."""
    if not reference or reference.get("EP_gl_nren_kWh_m2_anno") is None:
        return {"stato": "NON ESEGUITA", "motivo": "Manca un export DOCET dello stesso edificio."}
    actual_gl = float(result["EP_gl_nren_kWh_m2_anno"])
    expected_gl = float(reference["EP_gl_nren_kWh_m2_anno"])
    checks = {
        "EP_gl_nren": {
            "vivergia": actual_gl,
            "docet": expected_gl,
            "scostamento": abs(actual_gl - expected_gl) / expected_gl if expected_gl else None,
        }
    }
    expected_h = reference.get("EP_H_nren_kWh_m2_anno", reference.get("EP_H"))
    actual_h = result.get("bilancio", {}).get("EP_H_nren_kWh_m2_anno")
    if expected_h is not None and actual_h is not None:
        expected_h = float(expected_h)
        actual_h = float(actual_h)
        checks["EP_H"] = {
            "vivergia": actual_h,
            "docet": expected_h,
            "scostamento": abs(actual_h - expected_h) / expected_h if expected_h else None,
        }
    expected_class = reference.get("classe")
    actual_class = result.get("classe", {}).get("classe")
    if expected_class is not None:
        checks["classe"] = {"vivergia": actual_class, "docet": expected_class, "coincide": actual_class == expected_class}
    numeric_ok = all(item.get("scostamento") is not None and item["scostamento"] <= tolerance for key, item in checks.items() if key != "classe")
    class_ok = checks.get("classe", {}).get("coincide", True)
    return {"stato": "PASS" if numeric_ok and class_ok else "FAIL", "checks": checks, "tolleranza": tolerance}
