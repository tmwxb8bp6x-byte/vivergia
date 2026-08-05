"""Copilot server-side e intake documentale deterministico.

Il provider e' astratto: lo stub non chiama servizi esterni e non inventa dati.
Un provider AI reale potra' essere innestato senza spostare logica nel browser.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from edilizia.regolamento_comunale import carica_ruleset


AI_LABEL = "Preparato da AI · DA VALIDARE · supervisione umana"


class CopilotProvider(Protocol):
    def answer(self, message: str, *, vertical: str, context: dict[str, Any] | None = None) -> dict[str, Any]: ...


@dataclass
class StubCopilotProvider:
    """Provider locale per sviluppo: solo risposte deterministiche e citabili."""

    def answer(self, message: str, *, vertical: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        text = message.lower().strip()
        context = context or {}
        citations: list[dict[str, str]] = []
        if vertical == "edilizia":
            comune = str(context.get("comune") or "Torino")
            ruleset = carica_ruleset(comune)
            controls = ruleset.get("controlli", [])
            wanted = [c for c in controls if any(word in f"{c.get('descrizione', '')} {c.get('citazione', '')}".lower() for word in re.findall(r"[a-zàèìòù]{5,}", text))]
            selected = wanted[:2] or controls[:1]
            for item in selected:
                citation = item.get("citazione") or item.get("articolo")
                if citation:
                    citations.append({"testo": citation, "fonte": ruleset.get("manifest", {}).get("fonte", "ruleset comunale versionato")})
            if "manc" in text or "serve" in text:
                answer = f"Per {comune} risultano {len(controls)} controlli nel ruleset disponibile. I dati mancanti restano DA_PRODURRE e vanno verificati dal tecnico."
            elif citations:
                answer = f"Ho trovato un controllo pertinente nel ruleset di {comune}. La verifica è una proposta: conferma l'articolo con il tecnico."
            else:
                answer = f"Non ho una citazione sufficiente per {comune}. Stato VER: non formulo una regola."
        elif "manc" in text or "cosa serve" in text:
            answer = "Posso indicare solo i dati presenti nel contesto. I campi non disponibili restano VER; la firma e l'invio richiedono supervisione umana."
        elif vertical == "dogane" and "xml" in text:
            answer = "L'annuale può essere validato contro EnergiaElettrica_2021.xsd; il semestrale 2026 resta provvisorio finché manca l'XSD ufficiale."
            citations.append({"testo": "EnergiaElettrica_2021.xsd", "fonte": "backend/schema/EnergiaElettrica_2021.xsd"})
        else:
            answer = f"Contesto {vertical}: preparo una risposta preliminare usando solo dati disponibili. Per i dati mancanti: VER. Il professionista decide e valida."
        return {"answer": answer, "citations": citations, "stato": "SUGGERIMENTO_DA_VALIDARE", "ai_label": AI_LABEL}


def parse_unified_intake(text: str) -> dict[str, Any]:
    raw = str(text or "").strip()
    lower = raw.lower()
    kw_match = re.search(r"(\d+(?:[.,]\d+)?)\s*k(?:w|wp)\b", lower)
    vertical = "fv" if any(word in lower for word in ("fotovolta", "connessione", "inverter", "accumulo", "kwp")) else "ape" if "ape" in lower or "energet" in lower else "edilizia" if any(word in lower for word in ("scia", "cila", "edilizia", "sottotetto")) else "pnrr" if any(word in lower for word in ("pnrr", "mur", "posti", "studentato")) else "dogane" if "dogan" in lower or "accisa" in lower else "fv"
    location = re.sub(r"\b\d+(?:[.,]\d+)?\s*k(?:w|wp)\b", "", raw, flags=re.I)
    location = re.sub(r"\b(connessione|impianto|fotovoltaico|con|a|di|da|con accumulo)\b", " ", location, flags=re.I)
    location = re.sub(r"\s+", " ", location).strip(" ,.-") or None
    fields: dict[str, Any] = {"vertical": vertical, "stato": "PRECOMPILAZIONE_DA_VERIFICARE", "input_originale": raw}
    if kw_match:
        value = float(kw_match.group(1).replace(",", "."))
        fields["kwp" if "kwp" in lower else "potenza_kw"] = value
    if location:
        fields["ubicazione"] = location
    if "accumul" in lower:
        fields["accumulo"] = True
    fields["campi_da_confermare"] = ["verticale", "ubicazione", "potenza"]
    return fields


def extract_document_bytes(filename: str, content: bytes) -> dict[str, Any]:
    """Estrae soltanto pattern leggibili; nessun campo trovato viene inventato."""
    suffix = Path(filename or "").suffix.lower()
    text = ""
    extraction = "bytes_non_analizzati"
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
            import io
            text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(content)).pages)
            extraction = "testo_pdf"
        except Exception as exc:
            extraction = f"VER_PDF_NON_LEGGIBILE:{type(exc).__name__}"
    elif suffix in {".txt", ".csv", ".json"}:
        text = content.decode("utf-8", errors="replace")
        extraction = "testo_plain"
    fields: dict[str, Any] = {}
    patterns = {
        "foglio": r"(?:foglio|fg)\s*[:n.]?\s*([0-9]+)",
        "particella": r"(?:particella|mappale|part)\s*[:n.]?\s*([0-9]+)",
        "subalterno": r"(?:subalterno|sub)\s*[:n.]?\s*([0-9]+)",
        "pod": r"\b(IT\d{3}[A-Z]\d{8,})\b",
        "potenza_kw": r"(?:potenza|kw)\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)\s*kw\b",
    }
    for name, pattern in patterns.items():
        match = re.search(pattern, text, flags=re.I)
        if match:
            fields[name] = float(match.group(1).replace(",", ".")) if name == "potenza_kw" else match.group(1)
    return {"filename": Path(filename or "upload.bin").name, "bytes": len(content), "estrazione": extraction, "campi": fields, "campi_non_trovati": [name for name in patterns if name not in fields], "stato": "ESTRATTO_DA_VALIDARE" if fields else "VER_NESSUN_CAMPO_STRUTTURATO", "ai_label": AI_LABEL}
