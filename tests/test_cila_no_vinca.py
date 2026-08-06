import json
from pathlib import Path

from edilizia.cila_gate import gate_cila_corbara, gate_cila_nonvinca_torino
from edilizia.flusso import FlussoPratica
from edilizia.modello import Immobile, Intervento, PraticaEdilizia, Soggetto


BENCHMARK = Path(__file__).parents[1] / "dati" / "benchmark_cila_nonvinca_torino_viabidone.json"


def test_cila_torino_reale_e_trigger_vinca_opposto_a_corbara():
    benchmark = json.loads(BENCHMARK.read_text(encoding="utf-8"))
    pratica = PraticaEdilizia(
        id="torino-viabidone-cila-mude",
        committente=Soggetto("TITOLARE", "DATI OMESSI"),
        immobile=Immobile("Torino, Via Bidone", "Torino", "TO", vincoli={"rete_natura_2000": False}),
        intervento=Intervento("manutenzione straordinaria", "Strip out di finiture e partizioni non portanti", opere_strutturali=False),
    )
    quadro = FlussoPratica(pratica).genera_regole()
    torino = gate_cila_nonvinca_torino({
        "categoria": pratica.intervento.categoria,
        "opere_strutturali": pratica.intervento.opere_strutturali,
        "rete_natura_2000": False,
    })
    corbara = gate_cila_corbara({
        "categoria": "manutenzione straordinaria",
        "opere_strutturali": False,
        "parti_comuni_condominiali": True,
        "regime": "a titolo oneroso",
        "rete_natura_2000": True,
    })

    assert quadro["titolo"].codice == "CILA"
    assert torino["stato"] == "BOZZA_DA_VALIDARE"
    assert torino["benchmark"]["id"] == benchmark["meta"]["id"]
    assert torino["check"]["titolo_cila"]["stato"] == "OK"
    assert torino["check"]["vinca"]["stato"] == "NON_ATTIVATO"
    assert torino["check"]["endo_procedimento_ambientale"]["stato"] == "NON_PRESENTE"
    assert torino["nessun_endo_procedimento_ambientale"] is True
    assert not any(item["codice"] == "VINCA_SCREENING" for item in torino["checklist"])

    codes = {item["codice"] for item in torino["checklist"]}
    assert {"CILA_ART_6BIS", "ASSEVERAZIONE_TECNICO", "ELABORATI_GRAFICI", "INQUADRAMENTO_URBANISTICO_CATASTALE", "ALLEGATI_IMPRESA", "PROTOCOLLAZIONE_MUDE"} <= codes
    assert {"INTEGRAZIONE_MUDE", "FINE_LAVORI", "VOLTURA"} <= codes
    assert torino["identificativo_pratica"] == "01-001272-0001143563-2025"
    assert torino["cartiglio"].startswith("BOZZA DA VALIDARE")
    assert torino["residui_non_bloccanti"]

    # Coppia reale: Corbara dentro Natura 2000 attiva VINCA, Torino fuori non la attiva.
    assert corbara["checks"]["vinca"]["stato"] == "SCREENING_ATTIVATO_ESITO_ESCLUSIONE_DA_VALIDARE"
    assert torino["check"]["vinca"]["stato"] == "NON_ATTIVATO"
