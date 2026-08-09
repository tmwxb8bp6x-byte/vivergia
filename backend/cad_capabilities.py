"""Capability pack loader per azioni grafiche dichiarative e proattive.

I pack possono registrare solo alias di handler gia' presenti nel registry. Le
regole proattive producono proposte nella PatchPipeline; non applicano mai
modifiche direttamente.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Mapping

from .cad_ai_patches import PatchError, PatchPipeline, GraphicsActionRegistry


class CapabilityPackError(ValueError):
    pass


class CapabilityPackLoader:
    def __init__(self, registry: GraphicsActionRegistry | None = None) -> None:
        self.registry = registry or GraphicsActionRegistry()
        self._packs: list[dict[str, Any]] = []

    def load_directory(self, directory: str | Path) -> list[dict[str, Any]]:
        root = Path(directory)
        if not root.exists():
            return []
        loaded = []
        for path in sorted(root.glob("*.json")):
            loaded.append(self.load(path))
        return loaded

    def load(self, source: str | Path | Mapping[str, Any]) -> dict[str, Any]:
        if isinstance(source, Mapping):
            pack = dict(source)
        else:
            pack = json.loads(Path(source).read_text(encoding="utf-8"))
        pack_id = str(pack.get("id") or "").strip()
        if not pack_id or not pack.get("version"):
            raise CapabilityPackError("Capability pack senza id/versione")
        for action in pack.get("actions", []):
            alias = str(action.get("name") or "").strip()
            base = str(action.get("base_action") or "").strip()
            handler = self.registry.get(base)
            if not alias or not handler:
                raise CapabilityPackError(f"Azione capability non installabile: {alias or base}")
            self.registry.register(alias, handler)
        self._packs.append(pack)
        return {"id": pack_id, "version": str(pack["version"]), "azioni": [a["name"] for a in pack.get("actions", [])]}

    def summary(self) -> list[dict[str, Any]]:
        return [{"id": p["id"], "version": p["version"], "azioni": [a["name"] for a in p.get("actions", [])]} for p in self._packs]

    @staticmethod
    def _xy(item: Mapping[str, Any]) -> tuple[float, float]:
        center = item.get("center")
        if isinstance(center, (list, tuple)) and len(center) >= 2:
            return float(center[0]), float(center[1])
        return float(item.get("x_m", 0)) + float(item.get("width_m", 0)) / 2, float(item.get("y_m", 0)) + float(item.get("length_m", 0)) / 2

    def detect_and_propose(self, pipeline: PatchPipeline, scene: Mapping[str, Any]) -> list[dict[str, Any]]:
        results = []
        for pack in self._packs:
            for rule in pack.get("detections", []):
                if rule.get("type") != "module_near_obstacle":
                    continue
                threshold = float(rule.get("min_clearance_m", 0))
                for module in scene.get("modules", []):
                    for obstacle in scene.get("obstacles", []):
                        mx, my = self._xy(module)
                        ox, oy = self._xy(obstacle)
                        distance = math.hypot(mx - ox, my - oy)
                        if distance > threshold:
                            continue
                        intent = dict(rule.get("intent") or {})
                        intent["action"] = rule["action"]
                        intent["module_id"] = module["id"]
                        intent.setdefault("delta", rule.get("delta", {"x": 1.0}))
                        proposal = pipeline.preview(pipeline.propose(intent, source=f"capability:{pack['id']}"))
                        results.append({
                            "capability": pack["id"],
                            "rule": rule["id"],
                            "proposal": proposal,
                            "perche": rule.get("why", "Rilevata una condizione grafica da verificare."),
                            "impatto": rule.get("impact", "Modifica proposta in preview; verificare il progetto."),
                            "evidenza": {"modulo": module["id"], "ostacolo": obstacle["id"], "distanza_centri_m": round(distance, 3), "soglia_m": threshold},
                            "stato_output": "BOZZA_DA_VALIDARE",
                        })
        return results


__all__ = ["CapabilityPackError", "CapabilityPackLoader"]
