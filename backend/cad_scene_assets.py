"""Asset 3D server-side: asset reale quando disponibile, VER altrimenti."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PODENZANO_GLB_ENV = "VIVERGIA_PODENZANO_GLB"
DEFAULT_CANDIDATES = (
    ROOT / "storage" / "3d" / "podenzano" / "podenzano.glb",
    ROOT / "storage" / "assets" / "podenzano.glb",
)


def resolve_podenzano_glb() -> dict[str, Any]:
    configured = os.environ.get(PODENZANO_GLB_ENV)
    candidates = ([Path(configured)] if configured else []) + list(DEFAULT_CANDIDATES)
    for path in candidates:
        if path.is_file() and path.suffix.lower() == ".glb":
            return {"stato": "REALE_DISPONIBILE", "path": str(path.resolve()), "filename": path.name, "source": "asset locale configurato/censito"}
    return {
        "stato": "VER_ASSET_NON_DISPONIBILE",
        "path": None,
        "filename": None,
        "source": "Podenzano GLB georeferenziato non presente nel repo/materiali locali",
        "env_var": PODENZANO_GLB_ENV,
    }


def pontecorvo_3d_status() -> dict[str, Any]:
    return {
        "stato": "VER_3D_NON_DISPONIBILE",
        "source": "WMS/geodati senza asset 3D locale",
        "nota": "Pontecorvo non viene rappresentata come modello 3D reale.",
    }


__all__ = ["PODENZANO_GLB_ENV", "pontecorvo_3d_status", "resolve_podenzano_glb"]
