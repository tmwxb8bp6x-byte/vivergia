"""Asset 3D server-side: asset reale quando disponibile, VER altrimenti."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PODENZANO_GLB_ENV = "VIVERGIA_PODENZANO_GLB"
PONTECORVO_GLB_ENV = "VIVERGIA_PONTECORVO_GLB"
DEFAULT_CANDIDATES = (
    ROOT / "storage" / "3d" / "podenzano" / "podenzano.glb",
    ROOT / "storage" / "assets" / "podenzano.glb",
)
PONTECORVO_CANDIDATES = (
    ROOT / "storage" / "3d" / "pontecorvo" / "pontecorvo.glb",
    ROOT / "storage" / "assets" / "pontecorvo.glb",
)
VIA_BIDONE_GTLF = ROOT / "dati" / "edilizia-3d" / "via-bidone" / "via-bidone-shell.gltf"


def resolve_podenzano_glb() -> dict[str, Any]:
    return _resolve_glb(PODENZANO_GLB_ENV, DEFAULT_CANDIDATES, "Podenzano")


def resolve_pontecorvo_glb() -> dict[str, Any]:
    return _resolve_glb(PONTECORVO_GLB_ENV, PONTECORVO_CANDIDATES, "Pontecorvo")


def resolve_via_bidone_gltf() -> dict[str, Any]:
    if VIA_BIDONE_GTLF.is_file():
        return {
            "stato": "REALE_DISPONIBILE",
            "path": str(VIA_BIDONE_GTLF.resolve()),
            "filename": VIA_BIDONE_GTLF.name,
            "source": "via Bidone: shell GLTF reale da DWG con buffer incorporati",
            "site": "via-bidone",
            "label": "3D reale da DWG · BOZZA DA VALIDARE · revisione umana richiesta",
        }
    return {
        "stato": "VER_ASSET_NON_DISPONIBILE",
        "path": None,
        "filename": None,
        "source": "via Bidone GLTF reale da DWG non presente nel repo/materiali locali",
        "site": "via-bidone",
        "label": "M5 sintetico/VER · GLTF via Bidone non disponibile",
    }


def _resolve_glb(env_var: str, defaults: tuple[Path, ...], site: str) -> dict[str, Any]:
    configured = os.environ.get(env_var)
    candidates = ([Path(configured)] if configured else []) + list(defaults)
    for path in candidates:
        if path.is_file() and path.suffix.lower() == ".glb":
            return {
                "stato": "REALE_DISPONIBILE",
                "path": str(path.resolve()),
                "filename": path.name,
                "source": "asset locale configurato/censito",
                "site": site.lower(),
                "label": "3D reale — DTM RER 0.5 m / Tinitaly 10 m · ostacoli VER",
            }
    return {
        "stato": "VER_ASSET_NON_DISPONIBILE",
        "path": None,
        "filename": None,
        "source": f"{site} GLB georeferenziato non presente nel repo/materiali locali",
        "env_var": env_var,
    }


def pontecorvo_3d_status() -> dict[str, Any]:
    return {
        "stato": "VER_3D_NON_DISPONIBILE",
        "source": "WMS/geodati senza asset 3D locale",
        "nota": "Pontecorvo non viene rappresentata come modello 3D reale.",
    }


__all__ = ["PODENZANO_GLB_ENV", "PONTECORVO_GLB_ENV", "pontecorvo_3d_status", "resolve_podenzano_glb", "resolve_pontecorvo_glb", "resolve_via_bidone_gltf"]
