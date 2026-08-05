"""Gate CILA specialistico ancorato al caso reale Corbara/Attianese."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_PATH = ROOT / "dati" / "benchmark_cila_corbara_attianese.json"
CARTIGLIO = "BOZZA DA VALIDARE - il software non firma e non protocolla"


def _load_benchmark(path: Path = BENCHMARK_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def gate_cila_corbara(input_data: dict[str, Any]) -> dict[str, Any]:
    """Produce una checklist CILA preliminare e la confronta col benchmark."""
    benchmark = _load_benchmark()
    case = benchmark["caso_principale"]
    works = case["opere_reali"]

    categoria = str(input_data.get("categoria", "")).casefold()
    non_strutturale = input_data.get("opere_strutturali") is False
    parti_comuni = bool(input_data.get("parti_comuni_condominiali"))
    oneroso = str(input_data.get("regime", "")).casefold() == "a titolo oneroso"
    rete_natura_2000 = bool(input_data.get("rete_natura_2000"))
    categoria_ok = "manutenzione straordinaria" in categoria

    checks = {
        "titolo_cila": {
            "stato": "OK" if categoria_ok and non_strutturale else "VER_DIVERGENZA_INPUT",
            "codice": "CILA",
            "riferimento": case["base_legale"],
        },
        "asseverazione": {
            "stato": "RICHIESTA_DA_TECNICO_ABILITATO",
            "tecnico_benchmark": case["tecnico_asseverante"],
        },
        "parti_comuni": {
            "stato": "OK" if parti_comuni else "VER_DIVERGENZA_INPUT",
            "delibera": "RICHIESTA",
            "caso": "b.2",
        },
        "contributo": {
            "stato": "ONEROSO_DA_CALCOLARE" if oneroso else "VER_DIVERGENZA_INPUT",
            "base": "incidenza delle sole opere di urbanizzazione",
            "importo_lavori_eur": "VER_NON_ESTRATTO",
            "nota": "€333/€1.000 sono sanzioni template d.2/d.3, non costo pratica.",
        },
        "vinca": {
            "stato": "SCREENING_ATTIVATO_ESITO_ESCLUSIONE_DA_VALIDARE" if rete_natura_2000 else "NON_ATTIVATO",
            "area": "Rete Natura 2000 - Monti Lattari",
            "esito_benchmark": "esclusione dalla VINCA appropriata",
        },
    }

    def item(codice: str, titolo: str, stato: str, motivazione: str, fonte: str | None = None) -> dict[str, Any]:
        return {
            "codice": codice,
            "titolo": titolo,
            "stato": stato,
            "motivazione": motivazione,
            "fonte": fonte or benchmark["meta"]["url_fascicolo"],
            "validazione": CARTIGLIO,
        }

    checklist = [
        item("CILA_ART_6BIS", "CILA ex art. 6-bis d.P.R. 380/2001", "BOZZA", "Manutenzione straordinaria non strutturale.", case["base_legale"]),
        item("ASSEVERAZIONE_TECNICO", "Asseverazione del tecnico abilitato", "DA_FIRMARE_TECNICO", "La firma resta al tecnico asseverante.", case["tecnico_asseverante"]),
        item("DELIBERA_ASSEMBLEA", "Delibera assemblea condominiale", "DA_CLIENTE", "Opere su parti comuni: caso condominiale b.2.", case["ambito"]),
        item("CONTRIBUTO_URBANIZZAZIONE", "Contributo di costruzione", "DA_CALCOLARE", "Regime oneroso, commisurato alle opere di urbanizzazione.", case["regime"]),
        item("VINCA_SCREENING", "Screening VINCA Rete Natura 2000", "DA_VALIDARE", "Screening attivato; il fascicolo riporta possibile esclusione dalla VINCA appropriata.", case["vinca"]),
        item("RELAZIONE_TECNICA", "Relazione tecnica asseverata", "DA_GENERARE", "Descrive intonaci, pitturazioni, pavimentazione e impermeabilizzazione.", "RELAZIONE TECNICA_signed.pdf"),
        item("ELABORATI_GRAFICI", "Elaborati grafici e prospetti", "DA_GENERARE", "Tavole di stato/intervento e prospetti delle facciate.", "A2_Tematiche_signed.pdf"),
        item("CRONOPROGRAMMA", "Cronoprogramma lavori", "DA_GENERARE", "Allegato presente nel fascicolo reale.", "CRONOPROGRAMMA_signed.pdf"),
        item("STRALCIO_CATASTALE", "Stralcio catastale", "DA_GENERARE", "Particella 961 presente; subalterno/sezione restano VER.", case["riferimento_catastale"]),
        item("DOCUMENTAZIONE_FOTOGRAFICA", "Documentazione fotografica", "DA_GENERARE", "Documenta lo stato di fatto delle parti comuni.", "documentazione fotografica_signed.pdf"),
        item("COROGRAFIA", "Corografia", "DA_GENERARE", "Inquadramento territoriale dell'immobile.", "A3_Corografia-Condominio_signed.pdf"),
        item("PROTOCOLLAZIONE_COMUNE", "Protocollazione Comune", "RIFERIMENTO_REALE_DA_VERIFICARE", "Protocollo reale presente nel benchmark; nessuna protocollazione automatica.", case["protocollo"]),
    ]
    return {
        "stato": "BOZZA_DA_VALIDARE",
        "gate": "CILA_CORBARA_COPERTO_DA_CASO_REALE",
        "checks": checks,
        "checklist": checklist,
        "protocollo_riferimento": {
            "aoo": "Comune di Corbara",
            "numero": "10169",
            "data": "20/11/2025",
            "stato": "RIFERIMENTO_REALE_NON_GENERATO",
        },
        "importo_lavori_eur": "VER_NON_ESTRATTO",
        "sub_catastali": "VER",
        "opere_benchmark": works,
        "residui_non_bloccanti": [
            "passaggi interni SUAP/SUE non pubblicati",
            "eventuali integrazioni edilizie non pubblicate",
        ],
        "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana",
        "cartiglio": CARTIGLIO,
        "benchmark": {
            "id": benchmark["meta"]["id"],
            "fonte": benchmark["meta"]["fonte"],
            "url": benchmark["meta"]["url_fascicolo"],
            "stato": benchmark["meta"]["stato"],
        },
    }
