"""Regole fase 1 CILA/SCIA.

Le regole sono una proposta parametrica: la validazione finale spetta al tecnico
abilitato e all'ufficio competente, anche quando il riferimento normativo e noto.
"""
from __future__ import annotations

from .modello import Elaborato, Firmatario, Intervento, PraticaEdilizia, TitoloEdilizio
from .regolamento_comunale import verifica_regolamento_comunale


def _titolo(intervento: Intervento) -> TitoloEdilizio:
    categoria = intervento.categoria.lower()
    complessa = (
        intervento.opere_strutturali
        or intervento.cambio_destinazione
        or intervento.recupero_sottotetto
        or (intervento.incremento_volume_percento or 0) > 0
        or "ristrutturazione" in categoria
    )
    if complessa:
        return TitoloEdilizio("SCIA_ART_22", "Segnalazione certificata di inizio attività", "DPR 380/2001 art. 22")
    if "manutenzione straordinaria" in categoria or "restauro" in categoria:
        return TitoloEdilizio("CILA", "Comunicazione di inizio lavori asseverata", "DPR 380/2001 art. 6-bis")
    return TitoloEdilizio("VER_TITOLO", "Titolo edilizio da determinare", "DPR 380/2001 - verifica tecnica")


def _elaborati_scia() -> list[Elaborato]:
    return [
        Elaborato("REL_ASSEVERATA", "Relazione tecnica asseverata", "FIRMATO_DA", "ARCHITETTO"),
        Elaborato("STRUTTURALE_NTC", "Relazione e progetto strutturale NTC", "FIRMATO_DA", "STRUTTURISTA"),
        Elaborato("GEOLOGICA_SISMICA", "Relazione geologica e sismica", "FIRMATO_DA", "GEOLOGO"),
        Elaborato("ALLEGATO_ENERGETICO", "Allegato energetico regionale Piemonte", "FIRMATO_DA", "TERMOTECNICO"),
        Elaborato("RELAZIONE_ACUSTICA", "Relazione previsionale di clima acustico", "FIRMATO_DA", "ACUSTICO"),
        Elaborato("L13_ACCESSIBILITA", "Bozza relazione e tavole accessibilità L. 13/1989", "AUTO_GEN", note="Da verificare e sottoscrivere dal tecnico competente."),
        Elaborato("ETC_COPERTURA", "ETC copertura e tavola ancoraggi", "FIRMATO_DA", "STRUTTURISTA"),
        Elaborato("AMIANTO", "Indagine/prove amianto", "FIRMATO_DA", "LABORATORIO_AMIANTO"),
        Elaborato("MODULO_TAVOLA_COLORE", "Modulo edilizio e tavola gialli/rossi a colori", "AUTO_GEN"),
        Elaborato("TAVOLE_ARCH", "Tavole architettoniche stato di fatto/progetto", "AUTO_GEN"),
        Elaborato("RILIEVO", "Rilievo geometrico e fotografico dello stato di fatto", "AUTO_GEN"),
        Elaborato("FOTOGRAFICO", "Documentazione fotografica", "AUTO_GEN"),
        Elaborato("INQUADRAMENTO_URBANISTICO", "Inquadramento urbanistico e catastale", "AUTO_GEN"),
        Elaborato("COMPUTO", "Computo metrico estimativo", "AUTO_GEN"),
        Elaborato("PSC", "Piano di sicurezza e coordinamento", "FIRMATO_DA", "CSP_CSE"),
    ]


def _elaborati_cila() -> list[Elaborato]:
    return [
        Elaborato("MODULO_CILA", "Modulo CILA", "AUTO_GEN"),
        Elaborato("REL_ASSEVERATA", "Relazione tecnica asseverata", "FIRMATO_DA", "ARCHITETTO"),
        Elaborato("TAVOLE_ARCH", "Tavole stato di fatto e progetto", "AUTO_GEN"),
        Elaborato("FOTOGRAFICO", "Documentazione fotografica", "AUTO_GEN"),
        Elaborato("INQUADRAMENTO_URBANISTICO", "Inquadramento urbanistico e catastale", "AUTO_GEN"),
        Elaborato("COMPUTO", "Computo metrico estimativo", "AUTO_GEN"),
    ]


def _firmatari(titolo: str, intervento: Intervento) -> list[Firmatario]:
    if titolo == "SCIA_ART_22":
        return [
            Firmatario("ARCHITETTO", "autore e asseveratore della pratica"),
            Firmatario("STRUTTURISTA", "relazione strutturale, NTC ed ETC"),
            Firmatario("GEOLOGO", "relazione geologica/sismica"),
            Firmatario("TERMOTECNICO", "allegato energetico"),
            Firmatario("ACUSTICO", "relazione acustica"),
            Firmatario("CSP_CSE", "sicurezza cantieri"),
            Firmatario("LABORATORIO_AMIANTO", "prove e rapporto amianto", richiesto=False),
        ]
    return [
        Firmatario("ARCHITETTO", "asseverazione CILA"),
        Firmatario("IMPRESA", "dichiarazioni di competenza", richiesto=False),
    ]


def genera_quadro_riepilogativo(pratica: PraticaEdilizia) -> dict:
    titolo = _titolo(pratica.intervento)
    pratica.titolo = titolo
    pratica.elaborati = _elaborati_scia() if titolo.codice == "SCIA_ART_22" else _elaborati_cila()
    pratica.firmatari = _firmatari(titolo.codice, pratica.intervento)
    pratica.riferimenti_normativi = ["DPR 380/2001 art. 22", "DPR 380/2001 art. 6-bis", "L.R. Piemonte 16/2018", "D.L. 69/2024 Salva Casa", "D.Lgs. 81/2008"]
    pratica.stato = pratica.stato.REGOLA_GENERATA
    pratica.audit_event("QUADRO_RIEPILOGATIVO_GENERATO", {"titolo": titolo.codice, "elaborati": len(pratica.elaborati), "firmatari": len([f for f in pratica.firmatari if f.richiesto])})
    return {
        "titolo": titolo,
        "elaborati": pratica.elaborati,
        "firmatari": pratica.firmatari,
        "riferimenti_normativi": pratica.riferimenti_normativi,
        "regolamento_comunale": verifica_regolamento_comunale(pratica),
        "cartiglio": pratica.cartiglio,
    }
