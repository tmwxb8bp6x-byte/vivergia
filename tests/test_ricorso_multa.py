from datetime import date

from backend.ricorso_multa import genera_ricorso_multa_bozza


def test_ricorso_prefetto_calcola_60_giorni():
    result = genera_ricorso_multa_bozza(via="prefetto", data_notifica=date(2026, 1, 10))
    assert result["termine_giorni"] == 60
    assert result["termine_deposito"] == "2026-03-11"
    assert result["stato"] == "BOZZA_DA_VALIDARE"
    assert result["deposito_reale"] is False
    assert result["human_gate"] == "DA_VALIDARE_CITTADINO_IN_PROPRIO"


def test_ricorso_gdp_calcola_30_giorni_e_opzioni_motivi():
    result = genera_ricorso_multa_bozza(
        via="giudice_di_pace",
        data_notifica="2026-02-01",
        motivi_selezionati=["notifica o contestazione irregolare", "segnaletica o autorizzazione non coerente"],
    )
    assert result["termine_giorni"] == 30
    assert result["termine_deposito"] == "2026-03-03"
    assert result["contributo_unificato"]["stato"].startswith("OK_FONTE")
    selected = [item["motivo"] for item in result["motivi_opzioni"] if item["selezionato"]]
    assert selected == ["notifica o contestazione irregolare", "segnaletica o autorizzazione non coerente"]
    assert all(item["stato"] == "DA_VERIFICARE_DOCUMENTALMENTE" for item in result["motivi_opzioni"])
    assert result["invio_reale"] is False


def test_ricorso_rappresentanza_attiva_gate_avvocato():
    result = genera_ricorso_multa_bozza(via="prefetto", data_notifica="2026-01-01", rappresentanza=True)
    assert result["human_gate"] == "DA_VALIDARE_AVVOCATO"
    assert result["deposito_reale"] is False


def test_motivo_non_configurato_non_viene_inventato():
    try:
        genera_ricorso_multa_bozza(via="prefetto", data_notifica="2026-01-01", motivi_selezionati=["motivo inventato"])
    except ValueError as exc:
        assert "non presenti in config" in str(exc)
    else:
        raise AssertionError("un motivo non presente in config deve essere rifiutato")
