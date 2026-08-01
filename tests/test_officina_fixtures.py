import sys
import xml.etree.ElementTree as ET

import pytest

from backend.config import MOTORE_DOGANE_DIR
from backend.officina_fixtures import (
    DA_COMPLETARE,
    OFFICINA_FV_FIXTURES,
    fixture_to_seed_case,
    synthetic_monthly_readings,
)
from backend.seed import DEMO_SEED_CASES, seed_cases_for_mode
from backend.validators.adm_xml import is_energia_elettrica_xml_valid


if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))

from calcolo import calcola  # noqa: E402
from genera import SEMESTRALE_2026_SCHEMA_PROVVISORIO, genera_xml  # noqa: E402
from modello import Contatore, Dichiarazione, Impianto, MeseEnergia, Titolare  # noqa: E402
from parametri_fiscali import REGIME_FISCALE_RINNOVABILI_USO_ESENTE  # noqa: E402


ADM_NS = "http://energiaelettrica.jaxb.types.controlliEEGN.accise.adm.finanze.it"


def declaration_from_seed_case(case) -> Dichiarazione:
    return Dichiarazione(
        anno=case["anno_imposta"],
        periodo=case["periodo"],
        titolare=Titolare(
            codice_ditta=case["codice_ditta_adm"],
            ragione_sociale=case["denominazione"],
            partita_iva=case["cf_piva"],
            codice_fiscale=case["cf_piva"],
            ufficio_adm=case["ufficio_adm"],
        ),
        impianto=Impianto(
            potenza_kw=case["potenza_kw"],
            pod=case["pod"],
            ubicazione=case["ubicazione"],
            data_attivazione=case["data_attivazione"],
            regime=case["regime"],
            fonte=case["tipo"],
            regime_fiscale=case["regime_fiscale"],
        ),
        contatori=[Contatore("M1-DEMO", "M1"), Contatore("M2-DEMO", "M2")],
        mesi=[MeseEnergia(item["mese"], item["prodotta_kwh"], item["immessa_kwh"]) for item in case["letture"]],
        acconti_versati_eur=case["acconti_versati_eur"],
        regime_fiscale=case["regime_fiscale"],
    )


def test_formato_fixture_officina_multi_fascia_e_placeholder():
    assert {fixture.fascia_kw for fixture in OFFICINA_FV_FIXTURES} == {
        "20-50",
        "50-100",
        "100-200",
        "200-500",
    }

    for fixture in OFFICINA_FV_FIXTURES:
        payload = fixture.public_payload()
        assert payload["ente_edificio"]
        assert payload["ubicazione"]
        assert payload["potenza_kwp_dc"] > 20
        assert payload["potenza_kw_ac"] > 20
        assert payload["moduli"]["numero"] > 0
        assert payload["moduli"]["modello"]
        assert payload["moduli"]["watt"] > 0
        assert payload["inverter"]["numero"] > 0
        assert payload["inverter"]["modello"]
        assert payload["produzione_annua_kwh"] > 0
        assert payload["connessione"]["tipo"] in {"BT", "MT"}
        assert payload["connessione"]["tensione"]
        assert payload["connessione"]["fase"] in {"monofase", "trifase"}
        assert payload["cabina_trasformatore"]["presente"] in {True, False}
        assert payload["accumulo"]["presente"] in {True, False}
        assert payload["pod"]
        assert payload["riferimento_quadri_unifilare"]
        assert payload["campi_non_pubblici"]["letture_mensili_reali"] == DA_COMPLETARE
        assert payload["campi_non_pubblici"]["titolare_accise"] == DA_COMPLETARE
        assert payload["campi_non_pubblici"]["codice_ditta_adm"] == DA_COMPLETARE
        assert payload["campi_non_pubblici"]["licenza_officina"] == DA_COMPLETARE


@pytest.mark.parametrize("fixture", OFFICINA_FV_FIXTURES, ids=[fixture.fascia_kw for fixture in OFFICINA_FV_FIXTURES])
def test_fixture_fv_per_fascia_genera_annuale_valido_e_semestrale_provvisorio_accisa_zero(fixture, tmp_path):
    annual_case = fixture_to_seed_case(fixture, 2025, "ANNO")
    annual = declaration_from_seed_case(annual_case)
    annual_result = calcola(annual, quota_esente_kwh=annual.tot_autoconsumo, diritto_licenza_eur=0)

    assert annual.valida() == []
    assert annual_result.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE
    assert annual_result.accisa_dovuta_eur == 0.0
    assert annual_result.saldo_eur == 0.0
    assert list(annual_result.quadri) == ["A_produzione", "G_energia_ceduta_rete"]

    annual_xml = tmp_path / f"{fixture.key}-annuale.xml"
    genera_xml(annual, annual_result, str(annual_xml))
    assert is_energia_elettrica_xml_valid(annual_xml)
    annual_root = ET.parse(annual_xml).getroot()
    annual_order = [child.tag.split("}", 1)[-1] for child in annual_root if not callable(child.tag)]
    assert annual_order == ["Dich", "Anno", "A", "G"]
    assert annual_root.find(f"{{{ADM_NS}}}Dich/{{{ADM_NS}}}CodDitta").text == fixture.codice_ditta_placeholder_generazione

    sem_case = fixture_to_seed_case(fixture, 2026, "SEM1")
    semestrale = declaration_from_seed_case(sem_case)
    sem_result = calcola(semestrale, quota_esente_kwh=semestrale.tot_autoconsumo, diritto_licenza_eur=0)

    assert semestrale.valida() == []
    assert [mese.mese for mese in semestrale.mesi] == [1, 2, 3, 4, 5, 6]
    assert sem_result.accisa_dovuta_eur == 0.0

    sem_xml = tmp_path / f"{fixture.key}-sem1.xml"
    genera_xml(semestrale, sem_result, str(sem_xml))
    assert not is_energia_elettrica_xml_valid(sem_xml)
    sem_root = ET.parse(sem_xml).getroot()
    assert sem_root.tag == "DichiarazioneSemestraleEnergiaElettricaProvvisoria"
    assert sem_root.attrib["schema"] == SEMESTRALE_2026_SCHEMA_PROVVISORIO
    assert sem_root.find("Frontespizio/Periodo/Semestre").text == "1"
    assert sem_root.find("RiepilogoRegime/AccisaDovutaEUR").text == "0.00"
    assert sem_root.find("QuadroA") is not None
    assert sem_root.find("QuadroG") is not None
    assert sem_root.find("AutoconsumoUsoProprioEsente") is not None


def test_letture_sintetiche_coerenti_con_produzione_annua():
    readings = synthetic_monthly_readings(120000, 0.35)
    assert len(readings) == 12
    assert round(sum(item["prodotta_kwh"] for item in readings), 2) == 120000
    for item in readings:
        assert item["prodotta_kwh"] >= item["immessa_kwh"]


def test_seed_demo_staging_contiene_solo_dati_sintetici():
    demo_cases = list(seed_cases_for_mode("demo"))
    demo_keys = {case["key"] for case in demo_cases}

    assert demo_cases == DEMO_SEED_CASES
    assert "sintetico-45kw-annuale" in demo_keys
    assert all("Fixture Dossena" not in case["denominazione"] for case in demo_cases)
    assert all(case["cf_piva"] == "00000000000" for case in demo_cases)
    assert all(case["regime_fiscale"] in {REGIME_FISCALE_RINNOVABILI_USO_ESENTE, "assoggettato"} for case in demo_cases)
