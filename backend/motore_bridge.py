import dataclasses
import json
import sys
from typing import Any, Dict, List, Optional, Tuple

from . import models
from .config import MOTORE_DOGANE_DIR
from .storage import storage
from .validators.adm_xml import XSD_CORRENTE, validate_energia_elettrica_xml


if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))

from calcolo import calcola  # noqa: E402
from genera import SEMESTRALE_2026_SCHEMA_PROVVISORIO, genera_pdf, genera_xml  # noqa: E402
from modello import Contatore, Dichiarazione, Impianto, MeseEnergia, Titolare  # noqa: E402
from parametri_fiscali import REGIME_FISCALE_ASSOGGETTATO, REGIME_FISCALE_RINNOVABILI_USO_ESENTE  # noqa: E402
from parametri_tecnici import SOGLIA_OFFICINA_KW  # noqa: E402

from .dogane_framework import verifica_framework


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
        fonte=record.impianto.tipo,
        regime_fiscale=record.impianto.regime_fiscale,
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
        regime_fiscale=record.regime_fiscale or record.impianto.regime_fiscale,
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


def run_calculation(
    record: models.Dichiarazione,
    *,
    licenza_adm: str | None = None,
    diritto_licenza_eur: float | str | None = None,
) -> Tuple[Dict[str, Any], str, Optional[str]]:
    declaration = build_motore_declaration(record)
    quota_esente = None
    diritto = None
    obbligo_officina = declaration.impianto.potenza_kw > SOGLIA_OFFICINA_KW
    if not obbligo_officina:
        quota_esente = declaration.tot_autoconsumo
        diritto = 0
    elif declaration.regime_fiscale_effettivo == REGIME_FISCALE_RINNOVABILI_USO_ESENTE:
        quota_esente = declaration.tot_autoconsumo
        diritto = 0

    result = calcola(declaration, quota_esente_kwh=quota_esente, diritto_licenza_eur=diritto)
    snapshot = dataclasses.asdict(result)
    snapshot["a_debito"] = result.a_debito
    snapshot["obbligo_officina"] = obbligo_officina
    if not obbligo_officina:
        snapshot["classificazione_dogane"] = "sotto_soglia_non_dovuta"
    elif result.regime_fiscale == REGIME_FISCALE_ASSOGGETTATO:
        snapshot["classificazione_dogane"] = "officina_elettrica_assoggettata"
    else:
        snapshot["classificazione_dogane"] = "rinnovabili_uso_esente"
    snapshot["canale_invio"] = record.canale_invio
    snapshot["regime_fiscale"] = result.regime_fiscale
    snapshot["ai_label"] = "Preparato da AI · DA VALIDARE · supervisione umana"
    snapshot["dogane_framework"] = verifica_framework(
        declaration.impianto.potenza_kw,
        licenza_adm=licenza_adm,
        diritto_licenza_eur=diritto_licenza_eur,
        periodo=record.periodo,
    )

    pdf_ref = storage.ref_for(record.id, f"dichiarazione-{record.id}.pdf")
    genera_pdf(declaration, result, str(storage.path(pdf_ref)))

    xml_ref: Optional[str] = None
    if not obbligo_officina:
        snapshot["schema_version"] = None
        snapshot["xml_status"] = "NON_GENERATO_SOTTO_SOGLIA_ACCISA_NON_DOVUTA"
        snapshot["xml_validato"] = False
    elif record.periodo == "ANNO":
        xml_ref = storage.ref_for(record.id, f"dichiarazione-{record.id}-adm-2021.xml")
        genera_xml(declaration, result, str(storage.path(xml_ref)))
        validate_energia_elettrica_xml(storage.path(xml_ref))
        snapshot["schema_version"] = XSD_CORRENTE.name
        snapshot["xml_status"] = "XML_ANNUALE_ADM_VALIDATO"
        snapshot["xml_validato"] = True
        snapshot["xml_schema"] = XSD_CORRENTE.name
        snapshot["identificativi_adm_placeholder"] = "SINTETICO" in record.titolare.denominazione.upper()
    else:
        xml_ref = storage.ref_for(record.id, f"dichiarazione-{record.id}-semestrale-2026-provvisorio.xml")
        genera_xml(declaration, result, str(storage.path(xml_ref)))
        snapshot["schema_version"] = SEMESTRALE_2026_SCHEMA_PROVVISORIO
        snapshot["xml_status"] = "SEMESTRALE_2026_PROVVISORIO_NON_VALIDATO"
        snapshot["xml_validato"] = False
        snapshot["xml_schema"] = None

    return json.loads(json.dumps(snapshot, default=str)), pdf_ref, xml_ref
