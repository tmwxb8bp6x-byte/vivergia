"""Calcoli elettrici v1 e slot direttamente consumabili dal generatore unifilare."""
import json
from typing import Any, Dict

from . import models
from .audit import audit_event

STATO = "PROVVISORIO / DA VALIDARE"
RHO_CU = 0.0175


def _json(value: str | None) -> Dict[str, Any]:
    try:
        return json.loads(value or "{}")
    except json.JSONDecodeError:
        return {}


def _drop_v(amps: float, length_m: float, section_mm2: float, voltage: float) -> Dict[str, float]:
    delta = 2 * length_m * amps * RHO_CU / section_mm2
    return {"delta_v": round(delta, 2), "delta_percent": round(delta / voltage * 100, 2)}


def _standard_mcb(current: float) -> int:
    for value in (6, 10, 16, 20, 25, 32, 40, 50, 63):
        if value >= current * 1.25:
            return value
    return 63


def build_calcoli(commessa: models.Commessa, data: Dict[str, Any] | None = None) -> Dict[str, Any]:
    data = data or {}
    modules = _json(commessa.moduli_json)
    inverter = _json(commessa.inverter_json)
    connection = _json(commessa.connessione_json)
    strings = modules.get("sottocampi") or modules.get("stringhe") or []
    if not strings:
        strings = [{"id": "S1", "moduli": modules.get("numero", "DA COMPLETARE"), "imp_a": None, "length_m": 20}]
    string_results = []
    for index, item in enumerate(strings, 1):
        current = float(item.get("imp_a") or item.get("isc_a") or 0)
        section = float(item.get("sezione_mm2") or 4)
        voltage = float(item.get("vmp_v") or item.get("tensione_nominale_v") or 400)
        length = float(item.get("length_m") or 20)
        if item.get("delta_percent_real") is not None:
            drop = {"delta_v": item.get("delta_v_real"), "delta_percent": item["delta_percent_real"]}
            drop_source = "ancora"
        else:
            drop = _drop_v(current, length, section, voltage) if current else {"delta_v": None, "delta_percent": None}
            drop_source = "calcolo_provvisorio"
        string_results.append({
            "id": item.get("id", f"S{index}"), "moduli": item.get("moduli"), "potenza_wp": item.get("potenza_wp"),
            "corrente_imp_a": current or None, "tensione_v": voltage or None, "lunghezza_m": length,
            "cavo_tipo": "H1Z2Z2-K", "sezione_mm2": section, "protezione_stringa_a": 10,
            "sezionatore_dc_a": 16, "sezionatore_dc_v": 690, "fusibile_dc_a": None,
            "caduta_tensione": drop, "caduta_fonte": drop_source, "fonte": "ancora" if item.get("reale") else "provvisorio",
        })
    outputs = inverter.get("uscite") or []
    if not outputs:
        outputs = [{"id": f"INV{i+1}", "potenza_w": None, "corrente_a": None} for i in range(int(inverter.get("numero") or 1))]
    ac_results = []
    for item in outputs:
        current = float(item.get("corrente_a") or 0)
        ac_results.append({
            "id": item.get("id"), "potenza_w": item.get("potenza_w"), "corrente_a": current or None,
            "magnetotermico_a": 16 if current else None, "curva": "C", "cavo_tipo": "FG7(O)R",
            "sezione_mm2": 2.5, "lunghezza_m": item.get("length_m", 2),
            "differenziale_linea_fv_idn_ma": 300, "differenziale_linea_fv_tipo": "A",
            "differenziale_linea_utenze_idn_ma": 30, "differenziale_linea_utenze_tipo": "A",
        })
    max_ac = max((item["corrente_a"] or 0 for item in ac_results), default=0)
    dg_a = int(data.get("dg_a") or (16 if max_ac else _standard_mcb(max_ac)))
    return {
        "stato": STATO,
        "input": {"potenza_kwp_dc": commessa.potenza_kwp_dc, "potenza_kw_ac": commessa.potenza_kw_ac, "connessione": connection},
        "stringhe": string_results,
        "uscite_inverter": ac_results,
        "protezioni": {
            "DG": {"in_a": dg_a, "curva": "C", "poli": "4P", "fonte": "ancora" if data.get("dg_a") else "provvisorio"},
            "differenziale_linea_fv": {"idn_ma": 300, "tipo": "A", "rcm_integrato": "DA VERIFICARE", "nota": "Sul ramo FV; verificare coordinamento e prescrizioni del costruttore inverter."},
            "differenziale_linea_utenze": {"idn_ma": 30, "tipo": "A"},
            "SPI_DDI": {"modello": "ABB CM-UFD.M22", "funzione": "interfaccia e distacco rete", "validazione": STATO},
            "DC": {"cavo_tipo": "H1Z2Z2-K", "sezione_mm2": 4, "sezionatore_a": 16, "sezionatore_vdc": 690, "protezione_stringa_a": 10, "fusibile_a": None, "fusibile_nota": "non documentato nell'ancora; verificare con perito"},
        },
        "unifilare_slots": {
            "DG_In_A": dg_a, "FV_protezione_stringa_A": 10, "DC_cavo_tipo": "H1Z2Z2-K", "DC_cavo_sezione_mm2": 4,
            "DC_sezionatore_A": 16, "DC_sezionatore_V": 690, "DC_fusibile_A": None,
            "AC_FV_differenziale_Idn_mA": 300, "AC_FV_differenziale_tipo": "A",
            "AC_utenze_differenziale_Idn_mA": 30, "AC_utenze_differenziale_tipo": "A",
            "SPI_DDI": "ABB CM-UFD.M22",
        },
        "nota": "Calcoli v1: valori reali dell'ancora conservati; ogni dato non disponibile è provvisorio e richiede validazione professionale.",
    }


def persist_calcoli(session, commessa: models.Commessa, data: Dict[str, Any] | None = None, actor_id: int | None = None) -> models.CalcoloEsecutivo:
    snapshot = build_calcoli(commessa, data)
    version = session.query(models.CalcoloEsecutivo).filter_by(commessa_id=commessa.id).count() + 1
    record = models.CalcoloEsecutivo(commessa_id=commessa.id, versione=version, stato=STATO, risultato_json=json.dumps(snapshot, ensure_ascii=False))
    session.add(record)
    session.flush()
    audit_event(session, "CalcoloEsecutivo", record.id, "CREA_CALCOLI_ESECUTIVI", actor_id, {"commessa_id": commessa.id, "stato": STATO})
    return record


def payload(record: models.CalcoloEsecutivo) -> Dict[str, Any]:
    return {"id": record.id, "commessa_id": record.commessa_id, "versione": record.versione, "stato": record.stato, "calcoli": json.loads(record.risultato_json)}
