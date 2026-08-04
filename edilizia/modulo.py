"""Compilazione del MODULO edilizio (CILA/SCIA/PdC) dai dati della pratica.

Produce il MODELLO DATI del modulo unificato 2025 (sezioni standard), precompilato
a partire dall'INTAKE MINIMO: soggetti + immobile/catasto (+ visura via connettore).
Onesto (M1/M3): e' una BOZZA di modulo, non il modulo firmato; ogni campo che manca
resta VER, senza inventare nulla. Il tecnico verifica, asсевera e firma.
"""
from __future__ import annotations

from typing import Any

from .visura import visura_da_immobile

CARTIGLIO = "BOZZA MODULO DA VALIDARE/ASSEVERARE DAL TECNICO - IL SOFTWARE NON FIRMA"

# Codice modulo per titolo edilizio (modulistica unificata Accordo CU 27/03/2025).
_MODULO_PER_TITOLO = {
    "CILA": "Modulo CILA unificato",
    "SCIA_ART_22": "Modulo SCIA unificato (art. 22 DPR 380/2001)",
    "SCIA_ART_23": "Modulo SCIA alternativa al PdC (art. 23)",
    "PDC": "Modulo Permesso di Costruire",
}


def _val(v: Any, campo: str) -> Any:
    return v if v not in (None, "", []) else f"VER_{campo}_MANCANTE"


def _soggetto(s: Any) -> dict[str, Any]:
    return {
        "ruolo": getattr(s, "ruolo", None),
        "nome": _val(getattr(s, "nome", None), "NOME"),
        "codice_fiscale": _val(getattr(s, "codice_fiscale", None), "CF"),
        "email": getattr(s, "email", None),
        "abilitazione": getattr(s, "abilitazione", None),
    }


def _tecnico(pratica: Any) -> dict[str, Any]:
    for s in getattr(pratica, "soggetti", []) or []:
        ruolo = str(getattr(s, "ruolo", "")).lower()
        if any(k in ruolo for k in ("architett", "tecnic", "geometr", "ingegn", "progett")):
            return _soggetto(s)
    return {"ruolo": "TECNICO", "nome": "VER_TECNICO_DA_ASSOCIARE", "codice_fiscale": "VER_CF_MANCANTE", "abilitazione": "VER"}


def compila_modulo(pratica: Any) -> dict[str, Any]:
    """Ritorna il modello-dati del modulo precompilato + i campi ancora mancanti (VER)."""
    imm = pratica.immobile
    intv = pratica.intervento
    titolo = getattr(pratica, "titolo", None)
    titolo_cod = getattr(titolo, "codice", None)

    # Quadro immobile + catasto (dal minimo: comune, indirizzo, foglio/particella/sub)
    quadro_immobile = {
        "comune": _val(getattr(imm, "comune", None), "COMUNE"),
        "provincia": getattr(imm, "provincia", None),
        "indirizzo": _val(getattr(imm, "indirizzo", None), "INDIRIZZO"),
        "foglio": _val(getattr(imm, "foglio", None), "FOGLIO"),
        "particella": _val(getattr(imm, "particella", None), "PARTICELLA"),
        "subalterno": getattr(imm, "subalterno", None),
        "zona_prgc": getattr(imm, "zona_prgc", None) or "VER_ZONA_DA_INQUADRAMENTO",
    }

    # Visura (via connettore A2): rendita/intestatari se c'e' la chiave, altrimenti VER onesto
    visura = visura_da_immobile(imm)

    modulo = {
        "tipo_modulo": _MODULO_PER_TITOLO.get(titolo_cod, "VER_TITOLO_DA_DETERMINARE"),
        "titolo_edilizio": {"codice": titolo_cod, "riferimento": getattr(titolo, "riferimento", None)},
        "quadro_soggetti": {
            "titolare": _soggetto(pratica.committente),
            "tecnico_asseveratore": _tecnico(pratica),
        },
        "quadro_immobile": quadro_immobile,
        "quadro_catasto_visura": {
            "stato": visura.get("stato"),
            "rendita": visura.get("dati", {}).get("rendita") if isinstance(visura.get("dati"), dict) else None,
            "intestatari": visura.get("dati", {}).get("intestatari") if isinstance(visura.get("dati"), dict) else None,
            "nota": visura.get("nota"),
        },
        "quadro_intervento": {
            "categoria": _val(getattr(intv, "categoria", None), "CATEGORIA"),
            "descrizione": _val(getattr(intv, "descrizione", None), "DESCRIZIONE"),
            "recupero_sottotetto": getattr(intv, "recupero_sottotetto", None),
            "opere_strutturali": getattr(intv, "opere_strutturali", None),
        },
        "quadro_dichiarazioni": {
            "conformita_urbanistica": "VER_ASSEVERAZIONE_TECNICO",
            "rispetto_norme_sismiche": "VER_ASSEVERAZIONE_TECNICO",
            "titolarita": "VER_DA_VISURA_O_DICHIARAZIONE",
        },
        "quadro_allegati": [
            {"codice": e.codice, "titolo": e.titolo, "classificazione": e.classificazione}
            for e in (getattr(pratica, "elaborati", []) or [])
        ],
        "cartiglio": CARTIGLIO,
    }

    # Raccogli i campi ancora VER (cosa manca perche' il modulo sia completo)
    def _raccogli_ver(obj: Any, prefisso: str = "") -> list[str]:
        ver: list[str] = []
        if isinstance(obj, dict):
            for k, v in obj.items():
                ver.extend(_raccogli_ver(v, f"{prefisso}.{k}" if prefisso else k))
        elif isinstance(obj, str) and obj.startswith("VER"):
            ver.append(prefisso)
        return ver

    modulo["campi_mancanti"] = _raccogli_ver(modulo)
    modulo["completo"] = len(modulo["campi_mancanti"]) == 0
    return modulo
