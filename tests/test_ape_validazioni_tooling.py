from ape.caso_riferimento_completo import calculate_reference_complete
from ape.riconciliazione_docet import run_docet_reconciliation
from ape.validazione_reale import run_point_checks
from ape.motore import validate_against_docet


def test_complete_reference_exercises_absolute_ep_and_class():
    result = calculate_reference_complete()
    assert result["stato"] != "EP_NON_CALCOLABILE_VER"
    assert 0 < result["bilancio"]["EP_H_nd_kWh_m2_anno"] < 300
    assert result["bilancio"]["EP_H_nren_kWh_m2_anno"] is not None
    assert result["classe"]["classe"] in {"A4", "A3", "A2", "A1", "B", "C", "D", "E", "F", "G"}
    assert 15 < result["bilancio"]["EP_H_nd_kWh_m2_anno"] < 25
    assert result["EP_gl_nren_kWh_m2_anno"] == 54.619
    assert result["classe"]["classe"] == "A1"
    assert result["avvisi"] == []


def test_docet_runner_is_explicitly_not_executed_without_export():
    result = run_docet_reconciliation()
    assert result["riconciliazione"]["stato"] == "NON ESEGUITA"
    assert result["docet_input"]["EP_gl_nren_kWh_m2_anno"] is None


def test_docet_runner_checks_ep_h_ep_gl_and_class_when_export_is_supplied():
    result = calculate_reference_complete()
    validation = validate_against_docet(result, {
        "EP_H": result["bilancio"]["EP_H_nren_kWh_m2_anno"],
        "EP_gl_nren_kWh_m2_anno": result["EP_gl_nren_kWh_m2_anno"],
        "classe": result["classe"]["classe"],
    })
    assert validation["stato"] == "PASS"
    assert set(validation["checks"]) == {"EP_H", "EP_gl_nren", "classe"}


def test_real_ape_class_controls_remain_correct():
    rows = run_point_checks()
    assert len(rows) == 5
    assert all(row["classe_banda_ok"] for row in rows)


def test_solar_windows_without_envelope_transmission_raise_warning():
    from ape.motore import calculate_ape

    result = calculate_ape({
        "comune": "Genova",
        "superficie_utile_m2": 80,
        "volume_m3": 240,
        "involucro": [{"nome": "pareti", "area_m2": 100, "U_W_m2K": 0.8}],
        "serramenti": [{"area_m2": 10, "f_w_esposizione": 0.9, "irraggiamento_kwh_m2": 200}],
    })
    assert result["avvisi"][0]["codice"] == "FINES_TRE_SENZA_TRASMISSIONE"
    assert result["avvisi"][0]["stato"] == "VER_AVVISO"


def test_window_type_uses_official_m6_u_value():
    from ape.motore import _u_for

    result = _u_for({"tipo": "serramento", "tipo_serramento": "doppio_bassoemissivo"})
    assert result["U_W_m2K"] == 1.60
    assert result["stato"] == "OK_M6"
    assert result["provenienza"]["stato"] == "OK_M6"


def test_window_explicit_u_remains_ver_input():
    from ape.motore import _u_for

    result = _u_for({"tipo": "serramento", "tipo_serramento": "doppio_bassoemissivo", "U_W_m2K": 1.75})
    assert result["U_W_m2K"] == 1.75
    assert result["stato"] == "VER"


def test_unknown_window_type_is_explicit_ver_fallback():
    from ape.motore import _u_for

    result = _u_for({"tipo": "serramento", "tipo_serramento": "tipo_non_catalogato"})
    assert result["U_W_m2K"] is None
    assert result["stato"] == "VER_FALLBACK_U_SERRAMENTO_MANCANTE"


def test_certified_masonry_uses_product_resistance_and_provenance():
    from ape.motore import _u_for

    result = _u_for({"tipo": "parete", "muratura_certificata": "medico_thermoblocco_300_portante"})
    assert result["R_muratura_m2K_W"] == 2.79
    assert result["U_W_m2K"] == 0.3378
    assert result["stato"] == "OK_CERTIFICATO"
    assert "Istituto Giordano" in result["origine"]
    assert result["provenienza"]["stato"] == "OK_CERTIFICATO"


def test_certified_masonry_can_use_direct_u_with_intonaco():
    from ape.motore import _u_for

    result = _u_for({
        "tipo": "parete",
        "muratura_certificata": "medico_thermoblocco_300_portante",
        "muratura_certificata_modalita": "U_CON_INTONACO",
    })
    assert result["U_W_m2K"] == 0.336
    assert result["modalita"] == "U_CON_INTONACO"
    assert result["stato"] == "OK_CERTIFICATO"


def test_unknown_certified_masonry_is_explicit_ver_fallback():
    from ape.motore import _u_for

    result = _u_for({"tipo": "parete", "muratura_certificata": "prodotto_non_catalogato"})
    assert result["U_W_m2K"] is None
    assert result["stato"] == "VER_FALLBACK_MURATURA_CERTIFICATA_MANCANTE"


def test_junctions_use_external_psi_from_official_m6_dataset():
    from ape.motore import _bridge_for

    c1 = _bridge_for({"tipo": "C1", "lunghezza_m": 10})
    assert c1["psi_W_mK"] == -0.05
    assert c1["stato"] == "OK_M6"
    assert c1["sistema_misura"] == "ESTERNE"
    assert "conservativo" in c1["nota"]


def test_explicit_psi_remains_ver_input():
    from ape.motore import _bridge_for

    result = _bridge_for({"psi_W_mK": 0.06, "lunghezza_m": 10})
    assert result["psi_W_mK"] == 0.06
    assert result["stato"] == "VER"


def test_unknown_junction_is_explicit_ver_fallback():
    from ape.motore import _bridge_for

    result = _bridge_for({"tipo": "UNKNOWN", "lunghezza_m": 10})
    assert result["psi_W_mK"] is None
    assert result["stato"] == "VER_FALLBACK_PSI_GIUNZIONE_MANCANTE"


def test_official_seasonal_irradiation_uses_province_and_zone():
    from ape.clima import seasonal_irradiation

    south = seasonal_irradiation("Genova", "S")
    east = seasonal_irradiation("Genova", "E")
    north = seasonal_irradiation("Genova", "N")
    assert south["irraggiamento_kwh_m2"] == 439.15
    assert east["irraggiamento_kwh_m2"] == 259.35
    assert north["irraggiamento_kwh_m2"] == 108.25
    assert south["stato"] == east["stato"] == north["stato"] == "OK_M6"


def test_explicit_irradiation_is_ver_input():
    from ape.motore import calculate_ape

    result = calculate_ape({
        "comune": "Genova",
        "superficie_utile_m2": 80,
        "volume_m3": 240,
        "involucro": [{"nome": "pareti", "area_m2": 100, "U_W_m2K": 0.8}],
        "serramenti": [{"orientamento": "S", "area_m2": 10, "f_w_esposizione": 0.9, "irraggiamento_kwh_m2": 123.0}],
    })
    detail = result["bilancio"]["Q_sol_dettaglio"][0]
    assert detail["I_sol_kWh_m2"] == 123.0
    assert detail["irraggiamento_provenienza"]["stato"] == "VER"


def test_missing_irradiation_province_is_explicit_ver_fallback():
    from ape.clima import seasonal_irradiation

    result = seasonal_irradiation("Comune non mappato", "S")
    assert result["irraggiamento_kwh_m2"] is None
    assert result["stato"].startswith("VER_FALLBACK")


def test_junction_h_is_sum_of_length_times_external_psi():
    from ape.motore import calculate_ape

    result = calculate_ape({
        "comune": "Genova",
        "superficie_utile_m2": 80,
        "volume_m3": 240,
        "involucro": [{"nome": "pareti", "area_m2": 100, "U_W_m2K": 0.8}],
        "ponti_termici": [{"tipo": "C1", "lunghezza_m": 10}, {"tipo": "R1", "lunghezza_m": 2}],
        "serramenti": [{"area_m2": 10, "f_w_esposizione": 0.9, "irraggiamento_kwh_m2": 200}],
    })
    assert result["bilancio"]["H_ponte_termico_W_K"] == 0.6
    assert all(item["psi"]["stato"] == "OK_M6" for item in result["bilancio"]["ponti_termici_dettaglio"])
