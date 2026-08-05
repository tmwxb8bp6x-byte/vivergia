"""Composizione della BOZZA di modulo edilizio (CILA/SCIA/SuperSCIA/PdC).

Chiude la parte SCIA/CILA: (1) determina il TITOLO edilizio dall'intervento
(DPR 380/2001), (2) carica i quadri unificati e gli allegati base nazionali dal
template `dati/modulistica/modulistica_edilizia.json`, (3) DERIVA gli allegati
specifici del comune dai controlli del ruleset comunale (ogni adempimento/parere/
autorizzazione diventa un allegato richiesto). Riusa `compila_modulo` per i dati.

Onesto (M1/M3): e' una BOZZA. Il titolo e' PROPOSTO e va confermato dal tecnico
abilitato; il software non firma e non asservera. Nessun dato inventato: cio' che
manca resta VER / DA_PRODURRE.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .modello import TitoloEdilizio
from .modulo import compila_modulo
from .regolamento_comunale import carica_ruleset, verifica_regolamento_comunale

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "dati" / "modulistica" / "modulistica_edilizia.json"
CARTIGLIO = "BOZZA MODULO DA VALIDARE/ASSEVERARE DAL TECNICO - IL SOFTWARE NON FIRMA"


def carica_modulistica(path: str | Path = TEMPLATE) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def determina_titolo(intervento: Any) -> dict[str, Any]:
    """Propone il titolo edilizio (DPR 380/2001) dai dati dell'intervento.

    Euristica prudente: il titolo resta una PROPOSTA da confermare dal tecnico.
    """
    cat = str(getattr(intervento, "categoria", "") or "").lower()
    strutt = bool(getattr(intervento, "opere_strutturali", False))
    cambio = bool(getattr(intervento, "cambio_destinazione", False))
    sottotetto = bool(getattr(intervento, "recupero_sottotetto", False))
    incr = getattr(intervento, "incremento_volume_percento", None) or 0

    codice = "VER_TITOLO"
    motivo = "categoria/flag insufficienti: il tecnico determina il titolo"

    if "nuova costruzione" in cat or "ristrutturazione urbanistica" in cat or "nuova edificazione" in cat:
        codice, motivo = "PDC", "nuova costruzione / ristrutturazione urbanistica"
    elif "ristrutturazione" in cat:
        if incr > 0:
            codice, motivo = "PDC", "ristrutturazione con incremento di volume (pesante, art. 10)"
        elif strutt or cambio:
            codice, motivo = "SCIA_ART_23", "ristrutturazione edilizia su strutture / con cambio d'uso (art. 23, alternativa al PdC)"
        else:
            codice, motivo = "SCIA_ART_22", "ristrutturazione edilizia leggera (art. 22)"
    elif "manutenzione straordinaria" in cat or "restauro" in cat or "risanamento" in cat:
        codice = "SCIA_ART_22" if strutt else "CILA"
        motivo = "manutenzione straordinaria/restauro su parti strutturali (SCIA)" if strutt else "manutenzione straordinaria/restauro senza opere strutturali (CILA)"
    elif cambio or sottotetto:
        codice, motivo = "CILA", "cambio d'uso senza opere / recupero sottotetto (verifica LR): almeno CILA"
    elif "manutenzione ordinaria" in cat or "edilizia libera" in cat or "libera" in cat:
        codice, motivo = "EDILIZIA_LIBERA", "manutenzione ordinaria / edilizia libera (art. 6)"

    tmpl = carica_modulistica()
    tdef = tmpl["titoli"].get(codice, {})
    return {
        "codice": codice,
        "descrizione": tdef.get("descrizione", "Titolo edilizio da determinare"),
        "riferimento": tdef.get("riferimento", "DPR 380/2001 - verifica tecnica"),
        "stato": "PROPOSTO_DA_CONFERMARE" if codice != "VER_TITOLO" else "DA_DETERMINARE",
        "motivazione": motivo,
    }


def _allegati_e_verifiche_comunali(pratica: Any) -> tuple[str, list[dict], list[dict]]:
    """Deriva dagli esiti del ruleset comunale gli allegati richiesti (adempimenti)
    e le verifiche/dichiarazioni (controlli di conformita')."""
    rc = verifica_regolamento_comunale(pratica)
    comune = getattr(pratica.immobile, "comune", None)
    raw = carica_ruleset(comune)
    tipo_per_codice = {c["codice"]: c.get("tipo") for c in raw.get("controlli", [])}
    allegati: list[dict] = []
    verifiche: list[dict] = []
    for c in rc.get("controlli", []):
        tipo = tipo_per_codice.get(c["codice"])
        base = {
            "fonte_controllo": c["codice"],
            "titolo": c.get("descrizione"),
            "riferimento": c.get("citazione"),
            "gravita": c.get("gravita"),
            "esito_controllo": c.get("esito"),
        }
        if tipo in ("adempimento", "adempimento_condizionato"):
            stato = "DA_PRODURRE" if c.get("esito") in ("DA_PRODURRE", "VIOLAZIONE") else "DA_VERIFICARE"
            allegati.append({"codice": "ALL_" + c["codice"], "obbligo": "COMUNALE", "stato": stato, **base})
        else:
            verifiche.append({"stato": c.get("esito"), **base})
    return rc.get("stato_copertura", "COMUNE_NON_MAPPATO"), allegati, verifiche


def componi_bozza_modulo(pratica: Any) -> dict[str, Any]:
    """Compone la BOZZA completa del modulo: titolo + quadri unificati +
    dati precompilati + allegati base nazionali + allegati/verifiche del comune."""
    tmpl = carica_modulistica()

    # 1) Titolo: usa quello gia' determinato (regole) se valido, altrimenti proponilo.
    titolo_attuale = getattr(pratica, "titolo", None)
    if titolo_attuale and getattr(titolo_attuale, "codice", None) in tmpl["titoli"]:
        titolo_info = {
            "codice": titolo_attuale.codice,
            "descrizione": titolo_attuale.descrizione,
            "riferimento": titolo_attuale.riferimento,
            "stato": getattr(titolo_attuale, "stato", "PROPOSTO_DA_CONFERMARE"),
            "motivazione": "titolo determinato dalle regole",
        }
    else:
        titolo_info = determina_titolo(pratica.intervento)
        if titolo_info["codice"] in tmpl["titoli"]:
            pratica.titolo = TitoloEdilizio(titolo_info["codice"], titolo_info["descrizione"],
                                            titolo_info["riferimento"], stato="PROPOSTO_DA_CONFERMARE")

    code = titolo_info["codice"]
    tdef = tmpl["titoli"].get(code, {})

    # 2) Dati precompilati dai quadri esistenti (riuso compila_modulo: soggetti, immobile, visura...)
    base = compila_modulo(pratica)

    # 3) Allegati/verifiche specifici del comune, derivati dal ruleset dei controlli
    stato_copertura, allegati_comunali, verifiche_comunali = _allegati_e_verifiche_comunali(pratica)

    allegati_base = tdef.get("allegati_base", [])
    allegati_da_produrre = [a["codice"] for a in allegati_comunali if a.get("stato") == "DA_PRODURRE"]
    campi_mancanti = base.get("campi_mancanti", [])

    return {
        "tipo_modulo": tdef.get("descrizione", "VER_TITOLO_DA_DETERMINARE"),
        "titolo_edilizio": titolo_info,
        "quadri_modulo": tmpl["quadri_comuni"],
        "quadri_specifici_titolo": tdef.get("quadri_specifici", []),
        "dati_precompilati": {
            "quadro_soggetti": base.get("quadro_soggetti"),
            "quadro_immobile": base.get("quadro_immobile"),
            "quadro_catasto_visura": base.get("quadro_catasto_visura"),
            "quadro_intervento": base.get("quadro_intervento"),
            "quadro_dichiarazioni": base.get("quadro_dichiarazioni"),
        },
        "allegati_base_nazionali": allegati_base,
        "allegati_specifici_comunali": allegati_comunali,
        "verifiche_comunali": verifiche_comunali,
        "copertura_comunale": stato_copertura,
        "campi_mancanti": campi_mancanti,
        "allegati_da_produrre": allegati_da_produrre,
        "completo": len(campi_mancanti) == 0 and len(allegati_da_produrre) == 0,
        "cartiglio": CARTIGLIO,
    }


# alias pubblico
bozza_modulo = componi_bozza_modulo
