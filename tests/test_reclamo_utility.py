import pytest

from backend.reclamo_utility import (
    ReclamoUtilityError,
    genera_conciliazione_utility_bozza,
    genera_reclamo_utility_bozza,
)


def test_reclamo_energia_ente_e_tempo_arera():
    result = genera_reclamo_utility_bozza(settore="energia", forma="PEC")
    assert result["ente_destinatario"] == "Gestore energia/gas"
    assert result["tempo_risposta_giorni"] == 30
    assert result["tempo_risposta_stato"] == "OK_FONTE_ARERA"
    assert result["invio_reale"] is False


def test_reclamo_telefonia_tempo_non_inventato():
    result = genera_reclamo_utility_bozza(settore="telefonia", forma="RACCOMANDATA_AR")
    assert result["ente_destinatario"] == "Operatore telefonico"
    assert result["tempo_risposta_giorni"] is None
    assert result["tempo_risposta_stato"].startswith("VER_")
    assert result["forma"] == "RACCOMANDATA_AR"


def test_conciliazione_enti_corretti_e_gratuita():
    energia = genera_conciliazione_utility_bozza(settore="energia", reclamo_non_risolto=True)
    telefonia = genera_conciliazione_utility_bozza(settore="telefonia", reclamo_non_risolto=True)
    assert energia["ente_destinatario"] == "Servizio Conciliazione ARERA"
    assert telefonia["ente_destinatario"] == "Co.Re.Com. / ConciliaWeb"
    assert energia["gratuita"] is True
    assert telefonia["gratuita"] is True
    assert energia["invio_reale"] is False
    assert telefonia["invio_reale"] is False


def test_conciliazione_richiede_reclamo_non_risolto():
    with pytest.raises(ReclamoUtilityError):
        genera_conciliazione_utility_bozza(settore="energia", reclamo_non_risolto=False)
