from datetime import datetime, timedelta, timezone

from backend.connettori import ContestoConnettore, crea_connettore
from backend.adapters.indogana import DichiarazioneMeta
from backend.deleghe import DelegaStore, ProcuraDocumentaleProvider
from backend.gse_benchmark import load_sogliano_benchmark, reconcile_rid_input


def test_gse_rid_sogliano_benchmark_gate_and_bozza():
    benchmark = load_sogliano_benchmark()
    case = benchmark["caso_principale_RID026938"]
    incentive = case["incentivo"]
    input_case = {
        "potenza_kw": case["potenza_kw"],
        "convenzione_rid": case["convenzione_rid"],
        "base_legale_rid": case["base_legale_rid"],
        "regime_incentivante": incentive["regime"],
        "corrispettivo_gse_annuo_eur": case["corrispettivo_gse_annuo_eur"],
        "gestione_area_clienti": "Area Clienti GSE",
    }
    gate = reconcile_rid_input(input_case, benchmark)
    assert gate["stato"] == "GATE_OK_BENCHMARK_REALE"
    assert all(gate["checks"].values())
    assert "POD" in gate["ver"] and "fatture GSE" in gate["ver"]

    store = DelegaStore()
    delega = ProcuraDocumentaleProvider().crea(
        delegante_id="cliente-sogliano", delegato_id="professionista-12", ente="GSE", tipi_pratica=("GSE_RID",),
        documento_ref="storage/mandato-gse-rid.pdf", riferimento="MANDATO-GSE-RID026938",
        valida_da=datetime.now(timezone.utc) - timedelta(days=1), valida_a=datetime.now(timezone.utc) + timedelta(days=30),
    )
    store.aggiungi(delega, actor="12")
    delega.verifica_umana(actor="12")
    context = ContestoConnettore(pratica_id=826, delegante_id="cliente-sogliano", delegato_id="professionista-12", delega_verifier=store)
    connector = crea_connettore(
        "gse", pdf=b"%PDF-rid", xml=b'{"tipo":"RID026938"}', meta=DichiarazioneMeta(826, 2023, "ANNO", "Sogliano", "GSE826", "gse_portale"),
        context=context, gse_benchmark_ref=benchmark["meta"]["id"], gse_benchmark=benchmark, gse_input=input_case,
    )
    connector.prepara(); connector.valida()
    package = connector.pacchettizza()
    assert package.manifest["riconciliazione_benchmark"]["stato"] == "GATE_OK_BENCHMARK_REALE"
    assert package.manifest["tipo_pratica"] == "GSE_RID"
    assert package.manifest["watermark"] == "BOZZA DA VALIDARE - il software non firma"
    connector.richiedi_conferma_umana(); connector.conferma_umana(12)
    outcome = connector.invia()
    assert outcome.trasmesso is False
    assert outcome.stato == "GSE_PORTALE_STUB_NON_CONFIGURATO"
