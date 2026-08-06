import pytest

from backend.adapters.indogana import DichiarazioneMeta
from backend.connettori import ContestoConnettore, crea_connettore, registro_connettori


def _meta(canale="spid_cliente"):
    return DichiarazioneMeta(77, 2025, "ANNO", "Cliente test", "TOE77000C", canale)


def test_registro_plugin_connettori_espone_adm_e_placeholder():
    registry = {item["plugin_id"]: item for item in registro_connettori()}
    assert registry["adm_pudm"]["stato"] == "attivo"
    assert registry["adm_s2s"]["stato"] == "stub"
    for plugin in ("edistribuzione_modello_unico", "gse", "catasto_sister", "pagopa_f24"):
        assert registry[plugin]["stato"] == "non-configurato"
        assert registry[plugin]["requisiti_mancanti"]


def test_adm_manual_cycle_requires_human_confirmation_and_never_sends():
    context = ContestoConnettore(pratica_id=77)
    connector = crea_connettore("adm_pudm", pdf=b"%PDF", xml=b"<xml/>", meta=_meta(), context=context)

    connector.prepara()
    connector.valida()
    package = connector.pacchettizza()
    assert package.manifest["trasmissione_automatica"] is False
    connector.richiedi_conferma_umana()

    with pytest.raises(PermissionError, match="M3"):
        # Reset esplicito per provare la guardia prima della conferma.
        context.conferma_umana = False
        connector.invia()
    assert any(event["azione"] == "CONNETTORE_INVIO_BLOCCATO_M3" for event in context.audit)

    connector.conferma_umana(attore_utente_id=12)
    outcome = connector.invia()
    assert outcome.trasmesso is False
    assert outcome.stato == "DA_INVIARE_CLIENTE"
    assert context.stato == "IN_ATTESA_INVIO_CLIENTE"
    assert all("stato_prima" in event and "stato_dopo" in event for event in context.audit)
    assert any(event["azione"] == "CONNETTORE_CONFERMA_UMANA" for event in context.audit)


def test_adm_s2s_stub_protected_after_human_confirmation():
    context = ContestoConnettore(pratica_id=78)
    connector = crea_connettore("adm_s2s", pdf=b"%PDF", xml=b"<xml/>", meta=_meta("s2s"), context=context)
    connector.prepara()
    connector.valida()
    with pytest.raises(NotImplementedError, match="credenziali sandbox"):
        connector.pacchettizza()

    # Nessun invio può partire: lo stub si ferma prima della trasmissione reale.
    assert context.stato == "STUB_PROTETTO"
    assert any(event["azione"] == "CONNETTORE_PACCHETTIZZAZIONE_STUB_PROTETTO" for event in context.audit)
