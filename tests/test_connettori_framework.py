from datetime import datetime, timedelta, timezone

import pytest

from backend.adapters.indogana import DichiarazioneMeta
from backend.adapters.adm_s2s import AdmS2SConfig, MockAdmS2STransport
from backend.connettori import ContestoConnettore, crea_connettore, registro_connettori
from backend.deleghe import DelegaStore, ProcuraDocumentaleProvider, delega_adm_energia
from backend.connettori import tipi_pratica_gse


def _meta(canale="spid_cliente"):
    return DichiarazioneMeta(77, 2025, "ANNO", "Cliente test", "TOE77000C", canale)


def test_registro_plugin_connettori_espone_adm_e_placeholder():
    registry = {item["plugin_id"]: item for item in registro_connettori()}
    assert registry["adm_pudm"]["stato"] == "attivo"
    assert registry["adm_s2s"]["stato"] == "pronto-per-credenziali"
    for plugin in ("edistribuzione_modello_unico", "gse", "catasto_sister", "pagopa_f24"):
        assert registry[plugin]["stato"] == "non-configurato"
        assert registry[plugin]["requisiti_mancanti"]


def test_gse_registry_exposes_rid_and_future_types():
    tipi = {item["tipo"]: item for item in tipi_pratica_gse()}
    assert tipi["GSE_RID"]["stato"] == "PREDISPOSTO"
    assert tipi["GSE_CACER"]["stato"] == "NON_IMPLEMENTATO"
    assert tipi["GSE_SSP"]["stato"] == "NON_IMPLEMENTATO"


def test_gse_rid_portal_cycle_requires_active_gse_mandate_and_stays_stubbed():
    store = DelegaStore()
    provider = ProcuraDocumentaleProvider()
    delega = provider.crea(
        delegante_id="cliente-gse", delegato_id="professionista-12", ente="GSE", tipi_pratica=("GSE_RID",),
        documento_ref="storage/mandato-gse-rid.pdf", riferimento="MANDATO-GSE-001",
        valida_da=datetime.now(timezone.utc) - timedelta(days=1), valida_a=datetime.now(timezone.utc) + timedelta(days=30),
    )
    store.aggiungi(delega, actor="12")
    delega.verifica_umana(actor="12")
    context = ContestoConnettore(
        pratica_id=81, delegante_id="cliente-gse", delegato_id="professionista-12", delega_verifier=store,
    )
    connector = crea_connettore(
        "gse", pdf=b"%PDF-rid", xml=b'{"tipo_pratica":"GSE_RID"}',
        meta=_meta("gse_portale"), context=context,
        gse_benchmark_ref="Sogliano Ca'Vacchetti · riferimento reale da verificare",
    )
    connector.prepara(); connector.valida()
    package = connector.pacchettizza()
    assert package.manifest["tipo_pratica"] == "GSE_RID"
    assert package.manifest["accesso_portale"] == "NON_CONFIGURATO"
    connector.richiedi_conferma_umana(); connector.conferma_umana(12)
    outcome = connector.invia()
    assert outcome.trasmesso is False
    assert outcome.stato == "GSE_PORTALE_STUB_NON_CONFIGURATO"
    assert context.stato == "IN_ATTESA_INVIO_CLIENTE"
    assert any(event["azione"] == "DELEGA_VERIFICATA" for event in context.audit)
    assert any(event["azione"] == "DELEGA_USATA_PER_INVIO" for event in delega.audit)
    connector.registra_ricevuta("GSE-MOCK-RICEVUTA")
    connector.aggiorna_esito("DA_VALIDARE", fonte="mock")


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


def test_adm_s2s_full_cycle_validates_xsd_and_stops_before_network():
    adm_ns = "http://energiaelettrica.jaxb.types.controlliEEGN.accise.adm.finanze.it"
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<EnergiaElettrica xmlns="{adm_ns}">
  <Dich><CodDitta>ABC12345D</CodDitta><TipoSogg>L</TipoSogg><CodAtt>02</CodAtt>
  <ComUffAmm>Torino</ComUffAmm><ProvUffAmm>TO</ProvUffAmm><IndUffAmm>Via Roma 1</IndUffAmm></Dich>
  <Anno>2026</Anno>
</EnergiaElettrica>'''.encode()
    store = DelegaStore()
    delega = delega_adm_energia(
        delegante_id="cliente-77", delegato_id="professionista-12", documento_ref="storage/procura-adm.pdf",
        riferimento="PROCURA-ADM-2026-001", valida_da=datetime.now(timezone.utc) - timedelta(days=1),
        valida_a=datetime.now(timezone.utc) + timedelta(days=30),
    )
    store.aggiungi(delega, actor="12")
    delega.verifica_umana(actor="12")
    context = ContestoConnettore(
        pratica_id=78, delegante_id="cliente-77", delegato_id="professionista-12", delega_verifier=store,
    )
    transport = MockAdmS2STransport()
    connector = crea_connettore(
        "adm_s2s", pdf=b"%PDF", xml=xml, meta=_meta("s2s"), context=context,
        s2s_config=AdmS2SConfig(enabled=False, service_path="/DA/energia"), transport=transport,
    )
    connector.prepara()
    connector.valida()
    package = connector.pacchettizza()
    assert package.manifest["schema_xsd"] == "EnergiaElettrica_2021.xsd"
    assert package.manifest["stato"] == "PRONTO_PER_CREDENZIALI"
    connector.richiedi_conferma_umana()
    with pytest.raises(PermissionError, match="M3"):
        context.conferma_umana = False
        connector.invia()
    connector.conferma_umana(attore_utente_id=12)
    outcome = connector.invia()
    assert outcome.trasmesso is False
    assert outcome.stato == "AMBIENTE_PROVA_DISATTIVATO"
    assert transport.calls == []
    connector.registra_ricevuta("MOCK-RICEVUTA-001")
    connector.aggiorna_esito("RICEVUTA_OK", fonte="mock")
    assert context.stato == "ESITO_AGGIORNATO"
    assert any(event["azione"] == "CONNETTORE_VALIDA" and event["payload"]["stato"] == "OK_XSD_ADM" for event in context.audit)
    assert all("stato_prima" in event and "stato_dopo" in event for event in context.audit)
    assert any(event["azione"] == "DELEGA_VERIFICATA" for event in context.audit)
    assert any(event["azione"] == "DELEGA_USATA_PER_INVIO" for event in delega.audit)


def test_adm_s2s_blocks_before_confirmation_without_delegation():
    context = ContestoConnettore(pratica_id=79)
    connector = crea_connettore("adm_s2s", pdf=b"%PDF", xml=b"<xml/>", meta=_meta("s2s"), context=context)
    connector.prepara()
    with pytest.raises(PermissionError, match="delega"):
        connector.richiedi_conferma_umana()
    assert context.stato == "BLOCCATO_DELEGA"
    assert any(event["azione"] == "DELEGA_MANCANTE" for event in context.audit)


def test_adm_s2s_revoked_delegation_blocks_at_send():
    adm_ns = "http://energiaelettrica.jaxb.types.controlliEEGN.accise.adm.finanze.it"
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<EnergiaElettrica xmlns="{adm_ns}"><Dich><CodDitta>ABC12345D</CodDitta><TipoSogg>L</TipoSogg>
<CodAtt>02</CodAtt><ComUffAmm>Torino</ComUffAmm><ProvUffAmm>TO</ProvUffAmm>
<IndUffAmm>Via Roma 1</IndUffAmm></Dich><Anno>2026</Anno></EnergiaElettrica>'''.encode()
    store = DelegaStore()
    delega = delega_adm_energia(
        delegante_id="cliente-80", delegato_id="professionista-12", documento_ref="storage/procura-adm.pdf",
        riferimento="PROCURA-ADM-2026-002", valida_da=datetime.now(timezone.utc) - timedelta(days=1),
        valida_a=datetime.now(timezone.utc) + timedelta(days=30),
    )
    store.aggiungi(delega)
    delega.verifica_umana("12")
    context = ContestoConnettore(pratica_id=80, delegante_id="cliente-80", delegato_id="professionista-12", delega_verifier=store)
    connector = crea_connettore(
        "adm_s2s", pdf=b"%PDF", xml=xml, meta=_meta("s2s"), context=context,
        s2s_config=AdmS2SConfig(enabled=False, service_path="/DA/energia"), transport=MockAdmS2STransport(),
    )
    connector.prepara(); connector.valida(); connector.pacchettizza(); connector.richiedi_conferma_umana()
    store.revoca(delega.id, actor="12", motivo="Test revoca")
    connector.conferma_umana(12)
    with pytest.raises(PermissionError, match="revocata"):
        connector.invia()
    assert any(event["azione"] == "DELEGA_REVOCA" for event in delega.audit)


def test_adm_s2s_direct_adapter_cannot_bypass_human_confirmation():
    from backend.adapters.adm_s2s import AdmS2SAdapter

    adm_ns = "http://energiaelettrica.jaxb.types.controlliEEGN.accise.adm.finanze.it"
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<EnergiaElettrica xmlns="{adm_ns}"><Dich><CodDitta>ABC12345D</CodDitta><TipoSogg>L</TipoSogg>
<CodAtt>02</CodAtt><ComUffAmm>Torino</ComUffAmm><ProvUffAmm>TO</ProvUffAmm>
<IndUffAmm>Via Roma 1</IndUffAmm></Dich><Anno>2026</Anno></EnergiaElettrica>'''.encode()
    transport = MockAdmS2STransport()
    config = AdmS2SConfig(enabled=True, service_path="/DA/energia", username="u", password="p")
    adapter = AdmS2SAdapter(config=config, transport=transport)
    blocked = adapter.trasmetti(xml, _meta("s2s"))
    assert blocked.stato == "CONFERMA_UMANA_RICHIESTA"
    assert transport.calls == []
