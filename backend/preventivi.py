"""Calcolo deterministico di preventivo, scenari economici e SAL.

I prezzi e i valori dell'energia sono sempre input del caso: non sono listini
Vivergia e non costituiscono un'offerta commerciale definitiva.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from pathlib import Path
from typing import Any, Dict

from . import models
from .audit import audit_event
from .storage import storage


VALIDAZIONE = "PROVVISORIO / DA VALIDARE"

# Rese ricavate dai dati reali indicati nelle ancore; non sono un listino
# irradiativo generale. Per ubicazioni non calibrate il preventivo richiede la
# produzione annua come input esplicito.
RESE_ANCORA_KWH_KWP = {
    "segrate": 136237.0 / 119.11,
    "egea": 109450.0 / 80.10,
    "caab": 517500.0 / 449.82,
}


def money(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def stima_produzione_annua(commessa: models.Commessa) -> tuple[float, str] | None:
    testo = f"{commessa.codice} {commessa.denominazione} {commessa.ubicazione}".lower()
    resa = next((value for key, value in RESE_ANCORA_KWH_KWP.items() if key in testo), None)
    if resa is None:
        return None
    kwp = commessa.potenza_kwp_dc or commessa.potenza_kw_ac
    return round(float(kwp) * resa, 2), "ancora_calibrata"


def scenario(name: str, production: Decimal, ratio: Decimal, commessa: models.Commessa,
             costo_fv: Decimal, costo_storage: Decimal, storage_kwh: Decimal,
             value_self: Decimal, value_export: Decimal, annual_cost: Decimal,
             years: int) -> Dict[str, Any]:
    if not 0 <= ratio <= 1:
        raise ValueError("autoconsumo_ratio deve essere tra 0 e 1")
    if production < 0 or storage_kwh < 0 or years <= 0:
        raise ValueError("produzione, accumulo e anni devono essere non negativi; anni > 0")
    self_kwh = production * ratio
    exported = production - self_kwh
    investment = Decimal(str(commessa.potenza_kwp_dc or commessa.potenza_kw_ac)) * costo_fv + storage_kwh * costo_storage
    benefit = self_kwh * value_self + exported * value_export - annual_cost
    return {
        "nome": name,
        "produzione_annua_kwh": money(production),
        "autoconsumo_ratio": float(ratio),
        "autoconsumo_kwh": money(self_kwh),
        "immessa_kwh": money(exported),
        "investimento_eur": money(investment),
        "beneficio_annuo_netto_eur": money(benefit),
        "payback_anni": None if benefit <= 0 else float(investment / benefit),
        "roi_annuo": None if investment <= 0 else float(benefit / investment),
        "valore_periodo_netto_eur": money(benefit * Decimal(years) - investment),
        "anni_simulazione": years,
    }


def build_preventivo(commessa: models.Commessa, data: Dict[str, Any]) -> Dict[str, Any]:
    production_input = data.get("produzione_annua_kwh")
    source = "input_operatore"
    if production_input is None:
        estimate = stima_produzione_annua(commessa)
        if estimate is None:
            raise ValueError("produzione_annua_kwh obbligatoria per ubicazione non calibrata")
        production_input, source = estimate
    production = Decimal(str(production_input))
    ratio = Decimal(str(data["autoconsumo_ratio"]))
    ratio_storage = Decimal(str(data["autoconsumo_ratio_con_accumulo"] if data.get("autoconsumo_ratio_con_accumulo") is not None else ratio))
    common = [Decimal(str(data[key])) for key in ("costo_fv_eur_kwp", "costo_accumulo_eur_kwh", "accumulo_kwh", "valore_autoconsumo_eur_kwh", "valore_immessa_eur_kwh", "costi_annui_eur")]
    costo_fv, costo_storage, storage_kwh, value_self, value_export, annual_cost = common
    years = int(data["anni_simulazione"])
    scenari = [
        scenario("senza_accumulo", production, ratio, commessa, costo_fv, Decimal("0"), Decimal("0"), value_self, value_export, annual_cost, years),
        scenario("con_accumulo", production, ratio_storage, commessa, costo_fv, costo_storage, storage_kwh, value_self, value_export, annual_cost, years),
    ]
    total = scenari[1]["investimento_eur"]
    quotes = data.get("sal_quote") or {}
    if set(quotes) != {"acconto", "avanzamento", "saldo"} or abs(sum(float(v) for v in quotes.values()) - 1.0) > 1e-9:
        raise ValueError("sal_quote deve contenere acconto/avanzamento/saldo e sommare 1")
    sal = [{"fase": key, "quota": float(quotes[key]), "importo_eur": money(Decimal(str(total)) * Decimal(str(quotes[key])))}
           for key in ("acconto", "avanzamento", "saldo")]
    snapshot = {
        "commessa_id": commessa.id,
        "commessa_codice": commessa.codice,
        "validazione": VALIDAZIONE,
        "nota_economica": "Parametri economici inseriti dall'operatore; non sono un'offerta definitiva.",
        "scenari": scenari,
        "sal": sal,
        "sal_totale_eur": money(sum((Decimal(str(item["importo_eur"])) for item in sal), Decimal("0"))),
    }
    snapshot["produzione_stimata_kwh"] = money(production)
    snapshot["produzione_stima_fonte"] = source
    real = data.get("produzione_reale_ancora_kwh")
    if real is not None:
        real_decimal = Decimal(str(real))
        if real_decimal <= 0:
            raise ValueError("produzione_reale_ancora_kwh deve essere positiva")
        delta = (production - real_decimal) / real_decimal * Decimal("100")
        snapshot["produzione_reale_ancora_kwh"] = money(real_decimal)
        snapshot["scostamento_produzione_percento"] = float(delta.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        snapshot["produzione_gate_10_percento"] = abs(delta) <= Decimal("10")
        if not snapshot["produzione_gate_10_percento"]:
            raise ValueError("stima produzione fuori dal gate +/-10% dell'ancora")
    return snapshot


def render_pdf(snapshot: Dict[str, Any], path: Path) -> None:
    from weasyprint import HTML
    rows = "".join(
        f"<tr><td>{escape(item['nome'])}</td><td>{item['produzione_annua_kwh']:.2f}</td>"
        f"<td>{item['autoconsumo_kwh']:.2f}</td><td>{item['immessa_kwh']:.2f}</td>"
        f"<td>{item['investimento_eur']:.2f}</td><td>{item['beneficio_annuo_netto_eur']:.2f}</td></tr>"
        for item in snapshot["scenari"]
    )
    sal_rows = "".join(f"<li>{escape(item['fase'])}: {item['importo_eur']:.2f} EUR</li>" for item in snapshot["sal"])
    html = f"""<html><style>body{{font-family:Arial;font-size:12px}}table{{border-collapse:collapse}}td,th{{border:1px solid #aaa;padding:5px}}</style>
    <h1>Preventivo preliminare {escape(snapshot['commessa_codice'])}</h1><p>{escape(snapshot['nota_economica'])}</p>
    <table><tr><th>Scenario</th><th>Produzione kWh</th><th>Autoconsumo</th><th>Immessa</th><th>Investimento EUR</th><th>Beneficio annuo EUR</th></tr>{rows}</table>
    <h2>SAL provvisorio</h2><ul>{sal_rows}</ul></html>"""
    HTML(string=html).write_pdf(str(path))


def persist_preventivo(session, commessa: models.Commessa, data: Dict[str, Any], actor_id: int | None = None) -> models.Preventivo:
    snapshot = build_preventivo(commessa, data)
    version = (session.query(models.Preventivo).filter_by(commessa_id=commessa.id).count() + 1)
    record = models.Preventivo(commessa_id=commessa.id, versione=version, risultato_json=json.dumps(snapshot, ensure_ascii=False), validazione=VALIDAZIONE)
    session.add(record)
    session.flush()
    ref = storage.ref_for(record.id, f"preventivo-{record.versione}.pdf")
    render_pdf(snapshot, storage.path(ref))
    record.pdf_ref = ref
    audit_event(session, "Preventivo", record.id, "CREA_PREVENTIVO_SAL", actor_id, {"commessa_id": commessa.id, "validazione": VALIDAZIONE})
    return record


def payload(record: models.Preventivo) -> Dict[str, Any]:
    return {"id": record.id, "commessa_id": record.commessa_id, "versione": record.versione, "stato": record.stato,
            "validazione": record.validazione, "pdf_ref": record.pdf_ref, "risultato": json.loads(record.risultato_json)}
