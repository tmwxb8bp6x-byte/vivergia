import json
from pathlib import Path

from edilizia.cila_gate import gate_cila_corbara
from edilizia.flusso import FlussoPratica
from edilizia.modello import Immobile, Intervento, PraticaEdilizia, Soggetto


BENCHMARK = Path(__file__).parents[1] / "dati" / "benchmark_cila_corbara_attianese.json"


def test_cila_corbara_gate_coerente_con_fascicolo_reale():
    benchmark = json.loads(BENCHMARK.read_text(encoding="utf-8"))
    pratica = PraticaEdilizia(
        id="corbara-attianese-cila",
        committente=Soggetto("CONDOMINIO", "Palazzo Attianese Raffaele"),
        immobile=Immobile("Corbara", "Corbara", "SA", particella="961", vincoli={"rete_natura_2000": True}),
        intervento=Intervento(
            "manutenzione straordinaria",
            "Intonaci, pitturazione facciate/parapetti/ringhiere, pavimentazione e impermeabilizzazione copertura",
            opere_strutturali=False,
            dati_tecnici={"parti_comuni_condominiali": True, "rete_natura_2000": True},
        ),
    )
    quadro = FlussoPratica(pratica).genera_regole()
    result = gate_cila_corbara({
        "categoria": pratica.intervento.categoria,
        "opere_strutturali": pratica.intervento.opere_strutturali,
        "parti_comuni_condominiali": True,
        "regime": "a titolo oneroso",
        "rete_natura_2000": True,
    })

    assert quadro["titolo"].codice == "CILA"
    assert result["stato"] == "BOZZA_DA_VALIDARE"
    assert result["gate"] == "CILA_CORBARA_COPERTO_DA_CASO_REALE"
    assert result["benchmark"]["id"] == benchmark["meta"]["id"]
    assert result["checks"]["titolo_cila"]["stato"] == "OK"
    assert result["checks"]["asseverazione"]["stato"] == "RICHIESTA_DA_TECNICO_ABILITATO"
    assert result["checks"]["parti_comuni"]["stato"] == "OK"
    assert result["checks"]["contributo"]["stato"] == "ONEROSO_DA_CALCOLARE"
    assert result["checks"]["vinca"]["stato"] == "SCREENING_ATTIVATO_ESITO_ESCLUSIONE_DA_VALIDARE"

    codes = {item["codice"] for item in result["checklist"]}
    assert codes == {
        "CILA_ART_6BIS",
        "ASSEVERAZIONE_TECNICO",
        "DELIBERA_ASSEMBLEA",
        "CONTRIBUTO_URBANIZZAZIONE",
        "VINCA_SCREENING",
        "RELAZIONE_TECNICA",
        "ELABORATI_GRAFICI",
        "CRONOPROGRAMMA",
        "STRALCIO_CATASTALE",
        "DOCUMENTAZIONE_FOTOGRAFICA",
        "COROGRAFIA",
        "PROTOCOLLAZIONE_COMUNE",
    }
    assert result["protocollo_riferimento"] == {
        "aoo": "Comune di Corbara",
        "numero": "10169",
        "data": "20/11/2025",
        "stato": "RIFERIMENTO_REALE_NON_GENERATO",
    }
    assert result["importo_lavori_eur"] == "VER_NON_ESTRATTO"
    assert "333" not in str(result["importo_lavori_eur"])
    assert "1000" not in str(result["importo_lavori_eur"])
    assert all(item["validazione"] == "BOZZA DA VALIDARE - il software non firma e non protocolla" for item in result["checklist"])
