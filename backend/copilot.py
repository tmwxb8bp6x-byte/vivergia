"""Copilot server-side e intake documentale deterministico.

Il provider e' astratto: lo stub non chiama servizi esterni e non inventa dati.
Un provider AI reale potra' essere innestato senza spostare logica nel browser.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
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


def _ocr_file(path: Path) -> tuple[str, str]:
    executable = shutil.which("tesseract")
    if not executable:
        return "", "VER_OCR_TOOL_ASSENTE"
    try:
        result = subprocess.run([executable, str(path), "stdout", "-l", "ita+eng", "--psm", "6"], capture_output=True, text=True, timeout=30, check=False)
        if result.returncode != 0:
            return "", f"VER_OCR_FALLITO:{result.returncode}"
        return result.stdout, "ocr_tesseract_locale"
    except (OSError, subprocess.TimeoutExpired) as exc:
        return "", f"VER_OCR_FALLITO:{type(exc).__name__}"


def _ocr_content(filename: str, content: bytes) -> tuple[str, str]:
    suffix = Path(filename or "upload.bin").suffix.lower()
    with tempfile.TemporaryDirectory(prefix="vivergia-ocr-") as directory:
        source = Path(directory) / f"source{suffix or '.bin'}"
        source.write_bytes(content)
        if suffix == ".pdf":
            converter = shutil.which("pdftoppm")
            if not converter:
                return "", "VER_OCR_PDF_RENDERER_ASSENTE"
            prefix = Path(directory) / "page"
            try:
                subprocess.run([converter, "-f", "1", "-l", "3", "-r", "200", "-png", str(source), str(prefix)], capture_output=True, timeout=30, check=True)
            except (OSError, subprocess.SubprocessError) as exc:
                return "", f"VER_OCR_PDF_RENDER_FALLITO:{type(exc).__name__}"
            chunks = [_ocr_file(image)[0] for image in sorted(Path(directory).glob("page-*.png"))]
            return "\n".join(chunks), "ocr_tesseract_locale_pdf"
        if suffix in {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp"}:
            return _ocr_file(source)
    return "", "VER_TIPO_DOCUMENTO_NON_SUPPORTATO"


def extract_document_bytes(filename: str, content: bytes) -> dict[str, Any]:
    """Testo diretto prima, OCR locale dopo; ogni valore resta una proposta."""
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
    elif suffix in {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp"}:
        text, extraction = _ocr_content(filename, content)
    if not text.strip() and suffix == ".pdf":
        text, extraction = _ocr_content(filename, content)
    fields: dict[str, Any] = {}
    patterns = {
        "foglio": r"(?:foglio|fg)\s*[:n.]?\s*([0-9]+)",
        "particella": r"(?:particella|mappale|part)\s*[:n.]?\s*([0-9]+)",
        "subalterno": r"(?:subalterno|sub)\s*[:n.]?\s*([0-9]+)",
        "pod": r"\b(IT\d{3}[A-Z]\d{8,})\b",
        "potenza_kw": r"(?:potenza|kw)\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)\s*kw\b",
        "partita_iva": r"(?:p\.?\s*iva|partita\s+iva)\s*[:=]?\s*([0-9]{11})",
        "denominazione": r"(?:denominazione|ragione\s+sociale)\s*[:=]\s*([^\n,;]{2,100})",
        "sede": r"(?:sede\s+legale|indirizzo)\s*[:=]\s*([^\n;]{4,120})",
    }
    provenance: dict[str, str] = {}
    for name, pattern in patterns.items():
        match = re.search(pattern, text, flags=re.I)
        if match:
            fields[name] = float(match.group(1).replace(",", ".")) if name == "potenza_kw" else match.group(1).strip()
            provenance[name] = "OCR_LOCALE_DA_VERIFICARE" if extraction.startswith("ocr_") else "TESTO_DIRETTO_DA_VERIFICARE"
    return {"filename": Path(filename or "upload.bin").name, "bytes": len(content), "estrazione": extraction, "campi": fields, "campi_provenienza": provenance, "campi_ver": list(fields) if extraction.startswith("ocr_") else [], "campi_non_trovati": [name for name in patterns if name not in fields], "stato": "ESTRATTO_DA_VALIDARE" if fields else extraction if extraction.startswith("VER_") else "VER_NESSUN_CAMPO_STRUTTURATO", "ai_label": AI_LABEL}
