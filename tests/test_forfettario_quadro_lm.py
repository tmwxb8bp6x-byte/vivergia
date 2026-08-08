from backend.forfettario_calcolo import calcola_forfettario
from backend.forfettario_quadro_lm import genera_quadro_lm_bozza


def _calcolo(ricavi=40_000):
    return calcola_forfettario(
        ricavi, "69.20", "gestione_separata", False, False,
        "persona_fisica_libero_professionista",
    )


def test_quadro_lm_popola_righi_con_importi_calcolo():
    calcolo = _calcolo()
    result = genera_quadro_lm_bozza(calcolo, 2026)
    righi = result["righi"]
    assert result["stato"] == "BOZZA_DA_VALIDARE"
    assert righi["LM22_LM27"]["ricavi_componenti_eur"] == calcolo["ricavi_annui_eur"]
    assert righi["LM22_LM27"]["coefficiente_redditivita_percento"] == calcolo["coefficiente"]["coefficiente_percento"]
    assert righi["LM34"]["reddito_lordo_eur"] == calcolo["reddito_lordo_eur"]
    assert righi["LM35"]["contributi_previdenziali_deducibili_eur"] == calcolo["contributi_previdenziali_deducibili_eur"]
    assert righi["LM36"]["reddito_netto_imponibile_eur"] == calcolo["reddito_imponibile_eur"]
    assert righi["LM38_LM39"]["imposta_sostitutiva_eur"] == calcolo["imposta_sostitutiva"]["importo_eur"]
    assert righi["LM43_LM44"]["saldo_eur"] == calcolo["acconti"]["saldo_eur"]
    assert result["controlli_coerenza"]["reddito_lordo_coerente"] is True
    assert result["trasmissione_reale"] is False


def test_quadro_lm_usa_formula_imposta_e_startup():
    calcolo = calcola_forfettario(40_000, "69.20", "gestione_separata", True, False, "persona_fisica_libero_professionista")
    result = genera_quadro_lm_bozza(calcolo, 2026)
    imposta = result["righi"]["LM38_LM39"]
    assert imposta["aliquota_percento"] == 5.0
    assert imposta["imposta_sostitutiva_eur"] == round(calcolo["reddito_imponibile_eur"] * 0.05, 2)


def test_quadro_lm_blocca_gate_non_verde():
    result = genera_quadro_lm_bozza(_calcolo(86_000), 2026)
    assert result["stato"] == "BLOCCATO_GATE_FORFETTARIO"
    assert result["righi"] == {}
    assert result["trasmissione_reale"] is False
