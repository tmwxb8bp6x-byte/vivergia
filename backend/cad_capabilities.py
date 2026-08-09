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
                for intent, evidence in self._detect_rule(rule, scene):
                    intent["action"] = rule["action"]
                    proposal = pipeline.preview(pipeline.propose(intent, source=f"capability:{pack['id']}"))
                    results.append({
                        "capability": pack["id"],
                        "rule": rule["id"],
                        "proposal": proposal,
                        "perche": rule.get("why", "Rilevata una condizione grafica da verificare."),
                        "impatto": rule.get("impact", "Modifica proposta in preview; verificare il progetto."),
                        "evidenza": evidence,
                        "stato_output": "BOZZA_DA_VALIDARE",
                    })
        return results

    def _detect_rule(self, rule: Mapping[str, Any], scene: Mapping[str, Any]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        kind = rule.get("type")
        if kind == "module_near_obstacle":
            threshold = float(rule.get("min_clearance_m", 0))
            found = []
            for module in scene.get("modules", []):
                for obstacle in scene.get("obstacles", []):
                    mx, my = self._xy(module)
                    ox, oy = self._xy(obstacle)
                    distance = math.hypot(mx - ox, my - oy)
                    if distance <= threshold:
                        intent = dict(rule.get("intent") or {})
                        intent.update({"module_id": module["id"], "delta": rule.get("delta", {"x": 1.0})})
                        found.append((intent, {"modulo": module["id"], "ostacolo": obstacle["id"], "distanza_centri_m": round(distance, 3), "soglia_m": threshold}))
            return found
        if kind == "sconfinamento_bordo_falda":
            roof = scene.get("roof") or {}
            width, length = float(roof.get("width_m", 0)), float(roof.get("length_m", 0))
            found = []
            for module in scene.get("modules", []):
                x, y = self._xy(module)
                half_w, half_l = float(module.get("width_m", 0)) / 2, float(module.get("length_m", 0)) / 2
                violations = []
                if x - half_w < 0: violations.append("bordo_ovest")
                if x + half_w > width: violations.append("bordo_est")
                if y - half_l < 0: violations.append("bordo_nord")
                if y + half_l > length: violations.append("bordo_sud")
                if violations:
                    intent = dict(rule.get("intent") or {})
                    intent.update({"module_id": module["id"], "delta": rule.get("delta", {"x": 0.0, "y": 0.0})})
                    found.append((intent, {"modulo": module["id"], "bordi_superati": violations, "falda_m": {"width": width, "length": length}}))
            return found
        if kind == "ombra_inter_fila":
            max_gap = float(rule.get("max_row_gap_m", 2.0))
            found = []
            modules = list(scene.get("modules", []))
            for first in modules:
                fx, fy = self._xy(first)
                for second in modules:
                    if first["id"] == second["id"]:
                        continue
                    sx, sy = self._xy(second)
                    gap = abs(sy - fy)
                    overlap_x = min(fx + float(first.get("width_m", 0)) / 2, sx + float(second.get("width_m", 0)) / 2) - max(fx - float(first.get("width_m", 0)) / 2, sx - float(second.get("width_m", 0)) / 2)
                    if 0 < gap <= max_gap and overlap_x > 0:
                        intent = dict(rule.get("intent") or {})
                        intent.update({"module_id": second["id"], "delta": rule.get("delta", {"x": 0.0, "y": 1.0})})
                        found.append((intent, {"fila_a": first["id"], "fila_b": second["id"], "gap_righe_m": round(gap, 3), "sovrapposizione_x_m": round(overlap_x, 3), "soglia_gap_m": max_gap}))
            return found[:1]
        if kind == "stringa_sbilanciata":
            strings = list(scene.get("strings", []))
            counts = [len(item.get("module_ids", item.get("modules", []))) for item in strings]
            if len(set(counts)) > 1 and strings:
                target = next(item for item, count in zip(strings, counts) if count != max(counts))
                intent = dict(rule.get("intent") or {})
                intent.update({"string_id": target["id"], "delta": rule.get("delta", {"x": 0.0, "y": 0.0})})
                return [(intent, {"stringhe": [{"id": item["id"], "moduli": count} for item, count in zip(strings, counts)], "stringa_sbilanciata": target["id"]})]
            return []
        return []


__all__ = ["CapabilityPackError", "CapabilityPackLoader"]
