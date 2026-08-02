from __future__ import annotations

import re
from pathlib import Path

DOC_TYPES = {
    "relazione_tecnica": ("relazione", "technical report", "relazione tecnica"),
    "unifilare": ("unifilare", "schema elettrico", "single line"),
    "computo": ("computo", "elenco prezzi", "bill of quantities"),
    "capitolato": ("capitolato", "specification", "disciplinare"),
    "planimetria": ("planimetria", "layout", "pianta", "planimetry"),
}


def classify_document(filename: str, text: str = "") -> str:
    haystack = re.sub(r"[^a-z0-9]+", " ", f"{Path(filename).name} {text[:20000]}".lower())
    for kind, terms in DOC_TYPES.items():
        if any(re.search(rf"\b{re.escape(re.sub(r'[^a-z0-9]+', ' ', term))}\b", haystack) for term in terms):
            return kind
    return "other"
