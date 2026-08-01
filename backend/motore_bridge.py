import dataclasses
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from . import models
from .config import MOTORE_DOGANE_DIR
from .storage import storage


if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))

from calcolo import calcola  # noqa: E402
from genera import genera_pdf, genera_xml  # noqa: E402
from modello import Contatore, Dichiarazione, Impianto, MeseEnergia, Titolare  # noqa: E402


def _period_months(periodo: str) -> List[int]:
    if periodo == "SEM1":
        return list(range(1, 7))
    if periodo == "SEM2":
        return list(range(7, 13))
    return list(range(1, 13))


def build_motore_declaration(record: models.Dichiarazione) -> Dichiarazione:
    titolare = Titolare(
        codice_ditta=record.titolare.codice_ditta_adm,
        ragione_sociale=record.titolare.denominazione,
        partita_iva=record.titolare.cf_piva,
        codice_fiscale=record.titolare.cf_piva,
        ufficio_adm=record.titolare.ufficio_adm or "",
    )
    impianto = Impianto(
        potenza_kw=record.impianto.potenza_kw,
        pod=record.impianto.pod,
        ubicazione=record.impianto.ubicazione,
        data_attivazione=record.impianto.data_attivazione,
        regime=record.impianto.regime,
    )
    contatori = [
        Contatore(matricola=c.matricola, tipo=c.tipo)
        for c in sorted(record.impianto.contatori, key=lambda item: item.id)
    ]
    letture = [
        MeseEnergia(mese=l.mese, prodotta_kwh=l.prodotta_kwh, immessa_kwh=l.immessa_kwh)
        for l in sorted(record.letture, key=lambda item: item.mese)
    ]
    return Dichiarazione(
        anno=record.anno_imposta,
        titolare=titolare,
        impianto=impianto,
        contatori=contatori,
        mesi=letture,
        periodo=record.periodo,
        acconti_versati_eur=record.acconti_versati_eur,
    )


def validation_errors(record: models.Dichiarazione) -> List[str]:
    declaration = build_motore_declaration(record)
    errors = declaration.valida()
    expected = set(_period_months(record.periodo))
    found = {l.mese for l in record.letture}
    missing = sorted(expected - found)
    if missing:
        errors.append(f"Mancano letture per i mesi: {missing}.")
    return errors


def run_calculation(record: models.Dichiarazione) -> Tuple[Dict[str, Any], str, str]:
    declaration = build_motore_declaration(record)
    quota_esente = None
    diritto = None
    obbligo_officina = declaration.impianto.potenza_kw > 20
    if not obbligo_officina:
        quota_esente = declaration.tot_autoconsumo
        diritto = 0

    result = calcola(declaration, quota_esente_kwh=quota_esente, diritto_licenza_eur=diritto)
    snapshot = dataclasses.asdict(result)
    snapshot["a_debito"] = result.a_debito
    snapshot["obbligo_officina"] = obbligo_officina
    snapshot["schema_version"] = "bozza-vivergia-0.2"
    snapshot["canale_invio"] = record.canale_invio

    xml_ref = storage.ref_for(record.id, f"dichiarazione-{record.id}.xml")
    pdf_ref = storage.ref_for(record.id, f"dichiarazione-{record.id}.pdf")
    genera_xml(declaration, result, str(storage.path(xml_ref)))
    genera_pdf(declaration, result, str(storage.path(pdf_ref)))
    return json.loads(json.dumps(snapshot, default=str)), pdf_ref, xml_ref

