"""Istruttoria automatica da INTAKE MINIMO (indirizzo + catasto).

Da pochi dati (indirizzo, comune, foglio/particella/sub, committente) costruisce
la pratica, esegue il quadro (titolo, controlli comunali, normativa regionale,
geodati, riferimenti dinamici) e il modulo precompilato, e restituisce
l'ISTRUTTORIA + la checklist ONESTA di cosa manca perche' sia pronta per il tecnico.

Onesto (M1/M3): senza la descrizione dell'intervento il titolo resta da determinare;
il software non firma e non attesta conformita'. E' una BOZZA istruttoria.
"""
from __future__ import annotations

from typing import Any

from .modello import Immobile, Intervento, PraticaEdilizia, Soggetto
from .regole import genera_quadro_riepilogativo
from .modulo import compila_modulo
from .modulistica import componi_bozza_modulo


def costruisci_pratica(indirizzo: str, comune: str, *, provincia: str | None = None,
                       foglio: str | None = None, particella: str | None = None, subalterno: str | None = None,
                       committente: str | None = None, categoria: str | None = None,
                       descrizione: str | None = None, intervento_flags: dict[str, Any] | None = None) -> PraticaEdilizia:
    flags = intervento_flags or {}
    intervento = Intervento(
        categoria or "da determinare",
        descrizione or "intervento da descrivere (input tecnico/cliente)",
        incremento_volume_percento=flags.get("incremento_volume_percento"),
        recupero_sottotetto=flags.get("recupero_sottotetto", False),
        opere_strutturali=flags.get("opere_strutturali", False),
        cambio_destinazione=flags.get("cambio_destinazione", False),
    )
    immobile = Immobile(indirizzo, comune, provincia, foglio, particella, subalterno)
    pid = f"intake-{comune}-{foglio or 'x'}-{particella or 'x'}".lower().replace(" ", "-")
    return PraticaEdilizia(
        id=pid,
        committente=Soggetto("COMMITTENTE", committente or "DA COMPLETARE"),
        immobile=immobile,
        intervento=intervento,
    )


def istruttoria(indirizzo: str, comune: str, **kwargs: Any) -> dict[str, Any]:
    """Ritorna l'istruttoria automatica dall'intake minimo + checklist onesta."""
    categoria = kwargs.get("categoria")
    descrizione = kwargs.get("descrizione")
    pratica = costruisci_pratica(indirizzo, comune, **kwargs)
    quadro = genera_quadro_riepilogativo(pratica)
    modulo = compila_modulo(pratica)

    rc = quadro.get("regolamento_comunale", {}) or {}
    nr = quadro.get("normativa_regionale", {}) or {}
    cg = quadro.get("connettore_geodati", {}) or {}
    elaborati = pratica.elaborati or []

    checklist = {
        "titolo_da_confermare": (quadro["titolo"].codice == "VER_TITOLO") or not (categoria and descrizione),
        "campi_modulo_mancanti": modulo.get("campi_mancanti", []),
        "controlli_comunali_da_produrre": [c.get("codice") for c in rc.get("da_produrre", [])],
        "violazioni_rilevate": [c.get("codice") for c in rc.get("violazioni", [])],
        "elaborati_da_progetto_tecnico": [e.codice for e in elaborati if getattr(e, "classificazione", "") == "AUTO_GEN"],
        "elaborati_da_firmatario": [e.codice for e in elaborati if getattr(e, "classificazione", "") == "FIRMATO_DA"],
        "visura": modulo.get("quadro_catasto_visura", {}).get("stato"),
    }
    return {
        "intake": {"indirizzo": indirizzo, "comune": comune,
                   "foglio": kwargs.get("foglio"), "particella": kwargs.get("particella"), "subalterno": kwargs.get("subalterno")},
        "titolo": {"codice": quadro["titolo"].codice, "descrizione": quadro["titolo"].descrizione,
                   "riferimento": quadro["titolo"].riferimento},
        "regolamento_comunale": {"stato": rc.get("stato_copertura"),
                                 "violazioni": len(rc.get("violazioni", [])), "da_produrre": len(rc.get("da_produrre", []))},
        "normativa_regionale": {"stato": nr.get("stato_copertura"), "regione": nr.get("regione")},
        "connettore_geodati": {"stato": cg.get("stato_copertura"), "regione": cg.get("regione")},
        "riferimenti_normativi": quadro.get("riferimenti_normativi", []),
        "modulo": modulo,
        "modulo_completo": componi_bozza_modulo(pratica),
        "checklist": checklist,
        "cartiglio": pratica.cartiglio,
    }
