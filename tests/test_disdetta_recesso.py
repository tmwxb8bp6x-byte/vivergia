from backend.disdetta_recesso import genera_disdetta_recesso_bozza


def test_recesso_online_calcola_14_giorni():
    result = genera_disdetta_recesso_bozza(
        tipo="recesso_online",
        data_conclusione_o_attivazione="2026-08-01",
        forma="PEC",
        servizio="abbonamento online",
    )
    assert result["termine_giorni"] == 14
    assert result["termine_scadenza"] == "2026-08-15"
    assert result["termine_stato"] == "OK_FONTE"
    assert result["invio_reale"] is False


def test_disdetta_telefonia_usa_preavviso_30_giorni():
    result = genera_disdetta_recesso_bozza(
        tipo="disdetta_servizio",
        data_conclusione_o_attivazione="2026-08-01",
        servizio="telefonia",
        forma="RACCOMANDATA_AR",
    )
    assert result["termine_giorni"] == 30
    assert result["termine_scadenza"] == "2026-08-31"
    assert result["termine_stato"] == "OK_FONTE_AGCOM"
    assert result["forma"] == "RACCOMANDATA_AR"


def test_disdetta_generica_non_inventa_preavviso():
    result = genera_disdetta_recesso_bozza(
        tipo="disdetta",
        data_conclusione_o_attivazione="2026-08-01",
        servizio="fornitura energia",
    )
    assert result["termine_giorni"] is None
    assert result["termine_scadenza"] is None
    assert result["termine_stato"] == "VER"
    assert "VER" in result["testo"]


def test_disdetta_preavviso_esplicito_e_mai_invii():
    result = genera_disdetta_recesso_bozza(
        tipo="disdetta_servizio",
        data_conclusione_o_attivazione="2026-08-01",
        preavviso_giorni=45,
        forma="PEC",
    )
    assert result["termine_scadenza"] == "2026-09-15"
    assert result["termine_stato"] == "VER_PREAVVISO_DA_CONTRATTO"
    assert result["stato"] == "BOZZA_DA_VALIDARE"
    assert result["invio_reale"] is False
