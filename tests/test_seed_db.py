from backend import models
from backend.db import SessionLocal, init_db
from backend.motore_bridge import build_motore_declaration, run_calculation, validation_errors
from backend.seed import (
    FV_EXEMPT_ANNUAL_CASE,
    OFFICINA_MULTI_FASCIA_ANNUAL_CASES,
    OFFICINA_MULTI_FASCIA_SEMESTRALE_DEMO_CASES,
    SEED_CASES,
    SYNTHETIC_ANNUAL_CASE,
    UNDER_THRESHOLD_FIXTURES,
    seed_initial_data,
)
from parametri_fiscali import REGIME_FISCALE_ASSOGGETTATO, REGIME_FISCALE_RINNOVABILI_USO_ESENTE


def test_seed_fase_2_crea_fixture_e_alimenta_motore():
    init_db()
    with SessionLocal() as session:
        seed_initial_data(session)
        seed_codes = {case["codice_ditta_adm"] for case in SEED_CASES}
        titolari = (
            session.query(models.Titolare)
            .filter(models.Titolare.codice_ditta_adm.in_(seed_codes))
            .all()
        )
        assert len(titolari) == len(seed_codes)

        under_codes = {case["codice_ditta_adm"] for case in UNDER_THRESHOLD_FIXTURES}
        under_threshold = (
            session.query(models.Dichiarazione)
            .join(models.Titolare, models.Dichiarazione.titolare_id == models.Titolare.id)
            .filter(models.Titolare.codice_ditta_adm.in_(under_codes))
            .all()
        )
        assert len(under_threshold) == 6
        for record in under_threshold:
            assert record.periodo == "ANNO"
            assert record.anno_imposta <= 2025
            assert record.impianto.potenza_kw <= 20
            assert record.impianto.officina_elettrica is False
            assert len(record.letture) == 12
            assert validation_errors(record) == []
            declaration = build_motore_declaration(record)
            assert declaration.periodo == "ANNO"
            assert declaration.impianto.potenza_kw <= 20
            snapshot, _, _ = run_calculation(record)
            assert snapshot["obbligo_officina"] is False
            assert snapshot["accisa_dovuta_eur"] == 0.0

        synthetic = (
            session.query(models.Dichiarazione)
            .join(models.Titolare, models.Dichiarazione.titolare_id == models.Titolare.id)
            .join(models.Impianto, models.Dichiarazione.impianto_id == models.Impianto.id)
            .filter(models.Titolare.codice_ditta_adm == SYNTHETIC_ANNUAL_CASE["codice_ditta_adm"])
            .filter(models.Impianto.pod == SYNTHETIC_ANNUAL_CASE["pod"])
            .filter(models.Dichiarazione.anno_imposta == SYNTHETIC_ANNUAL_CASE["anno_imposta"])
            .filter(models.Dichiarazione.periodo == SYNTHETIC_ANNUAL_CASE["periodo"])
            .one()
        )
        assert "SINTETICO" in synthetic.titolare.denominazione
        assert synthetic.periodo == "ANNO"
        assert synthetic.anno_imposta == 2025
        assert synthetic.regime_fiscale == REGIME_FISCALE_ASSOGGETTATO
        assert synthetic.impianto.potenza_kw > 20
        assert len(synthetic.letture) == 12
        assert validation_errors(synthetic) == []
        declaration = build_motore_declaration(synthetic)
        assert declaration.periodo == "ANNO"
        assert declaration.impianto.potenza_kw == 45.0
        snapshot, _, _ = run_calculation(synthetic)
        assert snapshot["obbligo_officina"] is True
        assert snapshot["regime_fiscale"] == REGIME_FISCALE_ASSOGGETTATO
        assert snapshot["accisa_dovuta_eur"] > 0
        assert snapshot["diritto_licenza_eur"] > 0
        assert snapshot["diritto_licenza_in_liquidazione"] is False
        assert snapshot["saldo_eur"] == snapshot["accisa_dovuta_eur"] - snapshot["acconti_versati_eur"]

        fv_exempt = (
            session.query(models.Dichiarazione)
            .join(models.Titolare, models.Dichiarazione.titolare_id == models.Titolare.id)
            .join(models.Impianto, models.Dichiarazione.impianto_id == models.Impianto.id)
            .filter(models.Titolare.codice_ditta_adm == FV_EXEMPT_ANNUAL_CASE["codice_ditta_adm"])
            .filter(models.Impianto.pod == FV_EXEMPT_ANNUAL_CASE["pod"])
            .filter(models.Dichiarazione.anno_imposta == FV_EXEMPT_ANNUAL_CASE["anno_imposta"])
            .filter(models.Dichiarazione.periodo == FV_EXEMPT_ANNUAL_CASE["periodo"])
            .one()
        )
        assert fv_exempt.impianto.tipo == "FV"
        assert fv_exempt.anno_imposta == 2025
        assert fv_exempt.impianto.potenza_kw == 45.0
        assert fv_exempt.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE
        snapshot, _, _ = run_calculation(fv_exempt)
        assert snapshot["classificazione_dogane"] == "rinnovabili_uso_esente"
        assert snapshot["accisa_dovuta_eur"] == 0.0
        assert snapshot["diritto_licenza_eur"] == 0.0

        for case in OFFICINA_MULTI_FASCIA_ANNUAL_CASES + OFFICINA_MULTI_FASCIA_SEMESTRALE_DEMO_CASES:
            record = (
                session.query(models.Dichiarazione)
                .join(models.Titolare, models.Dichiarazione.titolare_id == models.Titolare.id)
                .join(models.Impianto, models.Dichiarazione.impianto_id == models.Impianto.id)
                .filter(models.Titolare.codice_ditta_adm == case["codice_ditta_adm"])
                .filter(models.Impianto.pod == case["pod"])
                .filter(models.Dichiarazione.anno_imposta == case["anno_imposta"])
                .filter(models.Dichiarazione.periodo == case["periodo"])
                .one()
            )
            assert record.impianto.tipo == "FV"
            assert record.impianto.potenza_kw > 20
            assert record.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE
            snapshot, _, _ = run_calculation(record)
            assert snapshot["classificazione_dogane"] == "rinnovabili_uso_esente"
            assert snapshot["accisa_dovuta_eur"] == 0.0
