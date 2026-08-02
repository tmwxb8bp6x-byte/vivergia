import csv
import io
import json
from datetime import datetime
from typing import Any, Dict, Iterable, List

from . import models
from .audit import audit_event

import sys
from .config import MOTORE_DOGANE_DIR
if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))
from parametri_tecnici import classificazione_soglia  # noqa: E402


BOZZA = "BOZZA"
REGIME_ESENTE = "rinnovabili_uso_esente"
REGIME_ASSOGGETTATO = "assoggettato"


def _number(value: Any) -> float | None:
    if value in (None, "", "DA COMPLETARE"):
        return None
    return float(str(value).replace(",", "."))


def classify_regime(potenza_kw_ac: float, regime_fiscale: str, potenza_kwp_dc: float | None = None) -> str:
    """Classifica l'ingresso, senza sostituire le regole del motore Dogane."""
    soglia = classificazione_soglia(potenza_kw_ac, potenza_kwp_dc)
    if soglia != "sopra_soglia":
        return soglia
    if regime_fiscale == REGIME_ESENTE:
        return "officina_sopra_soglia"
    return "officina_assoggettata"


def normalize_case(raw: Dict[str, Any]) -> Dict[str, Any]:
    modules = raw.get("moduli") or {}
    inverter = raw.get("inverter") or {}
    connection = raw.get("connessione")
    if isinstance(connection, dict):
        connection_data = connection
    else:
        connection_data = {
            "tipo": connection or "DA COMPLETARE",
            "tensione_v": raw.get("tensione_v"),
            "fasi": raw.get("fasi") or "DA COMPLETARE",
            "interfaccia": raw.get("interfaccia"),
            "stringhe": raw.get("stringhe"),
        }
    regime = raw.get("regime_fiscale") or raw.get("regime") or REGIME_ESENTE
    ac = _number(raw.get("potenza_kw_ac"))
    if ac is None:
        ac = _number(raw.get("potenza_kw")) or _number(raw.get("potenza_kwp"))
    if ac is None:
        raise ValueError("potenza_kw_ac o potenza_kwp obbligatoria")
    dc = _number(raw.get("potenza_kwp_dc", raw.get("potenza_kwp")))
    return {
        "codice": str(raw.get("id") or raw.get("key") or "commessa-importata"),
        "denominazione": str(raw.get("ente") or raw.get("denominazione") or "DA COMPLETARE"),
        "cf_piva": raw.get("cf_piva"),
        "sede": raw.get("sede") or raw.get("ubicazione"),
        "referente": raw.get("referente"),
        "email": raw.get("email"),
        "pod": raw.get("pod"),
        "ubicazione": str(raw.get("ubicazione") or "DA COMPLETARE"),
        "tipo_edificio": raw.get("tipo_edificio"),
        "potenza_kwp_dc": dc,
        "potenza_kw_ac": ac,
        "moduli": modules,
        "inverter": inverter,
        "accumulo": {
            "presente": bool(raw.get("accumulo", False)) if not isinstance(raw.get("accumulo"), dict) else raw["accumulo"].get("presente", True),
            "kwh": raw.get("accumulo_kwh"),
        } if not isinstance(raw.get("accumulo"), dict) else raw["accumulo"],
        "connessione": connection_data,
        "regime_fiscale": regime,
        "fonte": {
            "origine": raw.get("fonte"),
            "classificazione_attesa": raw.get("classificazione_attesa"),
            "riferimento_disegni_unifilare": raw.get("riferimento_disegni_unifilare"),
            "futuro_motore_disegni": bool(raw.get("riferimento_disegni_unifilare")),
            "m2_non_accise": bool(raw.get("m2_non_accise")),
        },
    }


def create_commessa(session, data: Dict[str, Any], actor_id: int | None = None) -> models.Commessa:
    item = normalize_case(data)
    existing = session.query(models.Commessa).filter(models.Commessa.codice == item["codice"]).first()
    if existing is not None:
        audit_event(session, "Commessa", existing.id, "RIUSA_COMMESSA_IMPORTATA", actor_id, {
            "codice": existing.codice, "stato": existing.stato,
        })
        return existing
    classification = classify_regime(item["potenza_kw_ac"], item["regime_fiscale"], item["potenza_kwp_dc"])
    record = models.Commessa(
        codice=item["codice"], stato=BOZZA, denominazione=item["denominazione"], cf_piva=item["cf_piva"],
        sede=item["sede"], referente=item["referente"], email=item["email"], pod=item["pod"],
        ubicazione=item["ubicazione"], tipo_edificio=item["tipo_edificio"], potenza_kwp_dc=item["potenza_kwp_dc"],
        potenza_kw_ac=item["potenza_kw_ac"], moduli_json=json.dumps(item["moduli"], ensure_ascii=False),
        inverter_json=json.dumps(item["inverter"], ensure_ascii=False), accumulo_json=json.dumps(item["accumulo"], ensure_ascii=False),
        connessione_json=json.dumps(item["connessione"], ensure_ascii=False), regime_fiscale=item["regime_fiscale"],
        classificazione_regime=classification, fonte_json=json.dumps(item["fonte"], ensure_ascii=False),
    )
    session.add(record)
    session.flush()
    audit_event(session, "Commessa", record.id, "CREA_COMMESSA_BOZZA", actor_id, {
        "codice": record.codice, "stato_dopo": BOZZA, "classificazione_regime": classification,
    })
    return record


def parse_import(content: bytes, filename: str) -> List[Dict[str, Any]]:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if suffix == "json":
        payload = json.loads(content.decode("utf-8"))
        return payload.get("casi", payload) if isinstance(payload, dict) else payload
    if suffix == "csv":
        return list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
    raise ValueError("Formato non supportato: usare JSON o CSV. PDF: estrazione PROVVISORIA/DA VALIDARE.")


def commessa_payload(record: models.Commessa) -> Dict[str, Any]:
    decode = lambda value: json.loads(value or "{}")
    return {
        "id": record.id, "codice": record.codice, "stato": record.stato,
        "denominazione": record.denominazione, "cf_piva": record.cf_piva, "sede": record.sede,
        "referente": record.referente, "email": record.email, "pod": record.pod,
        "ubicazione": record.ubicazione, "tipo_edificio": record.tipo_edificio,
        "potenza_kwp_dc": record.potenza_kwp_dc, "potenza_kw_ac": record.potenza_kw_ac,
        "moduli": decode(record.moduli_json), "inverter": decode(record.inverter_json),
        "accumulo": decode(record.accumulo_json), "connessione": decode(record.connessione_json),
        "regime_fiscale": record.regime_fiscale, "classificazione_regime": record.classificazione_regime,
        "fonte": decode(record.fonte_json), "created_at": record.created_at.isoformat(),
        "updated_at": record.updated_at.isoformat(),
    }
