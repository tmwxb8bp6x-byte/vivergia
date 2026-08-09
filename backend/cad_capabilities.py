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
    _ENGINE_TYPES = {
        "aabb_module_obstacle_overlap": "module_obstacle_overlap",
        "module_obstacle_clearance_below_threshold": "module_near_obstacle",
        "interrow_shadow_pitch_below_threshold": "ombra_inter_fila",
        "module_outside_roof_bounds": "sconfinamento_bordo_falda",
        "string_module_count_imbalance": "stringa_sbilanciata",
    }
    _ACTION_BASES = {
        "add_keepout_zone": "move_module",
        "move_module_to_nearest_safe_cell": "move_module",
        "set_module_clearance": "move_module",
        "increase_row_pitch": "change_roof",
        "trim_to_roof_boundary": "move_module",
        "rebalance_string_modules": "move_string",
        "split_string": "move_string",
        "assign_module_to_mppt": "move_string",
        "add_preview_annotation": "change_roof",
        "mark_ver_review_required": "change_roof",
        "request_professional_review": "change_roof",
    }

    def __init__(self, registry: GraphicsActionRegistry | None = None, threshold_directory: str | Path | None = None, datasheet_directory: str | Path | None = None) -> None:
        self.registry = registry or GraphicsActionRegistry()
        self._packs: list[dict[str, Any]] = []
        self.threshold_directory = Path(threshold_directory) if threshold_directory else Path(__file__).resolve().parents[1] / "dati" / "soglie-normative"
        self._thresholds = self._load_thresholds()
        self.datasheet_directory = Path(datasheet_directory) if datasheet_directory else Path(__file__).resolve().parents[1] / "dati" / "datasheet-moduli-inverter"
        self._modules, self._inverters, self._string_rules = self._load_datasheets()

    def _load_thresholds(self) -> dict[str, list[dict[str, Any]]]:
        by_capability: dict[str, list[dict[str, Any]]] = {}
        if not self.threshold_directory.exists():
            return by_capability
        for path in sorted(self.threshold_directory.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            entries = data.get("thresholds") if isinstance(data.get("thresholds"), list) else [data]
            for entry in entries:
                capability_id = entry.get("capability_id")
                if capability_id:
                    by_capability.setdefault(str(capability_id), []).append(entry)
        return by_capability

    def _load_datasheets(self) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[tuple[str, str], dict[str, Any]]]:
        modules: dict[str, dict[str, Any]] = {}
        inverters: dict[str, dict[str, Any]] = {}
        rules: dict[tuple[str, str], dict[str, Any]] = {}
        extracted = self.datasheet_directory / "extracted_parameters"
        for filename, target in (("modules.json", modules), ("inverters.json", inverters)):
            path = extracted / filename
            if not path.exists():
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            key = "modules" if filename == "modules.json" else "inverters"
            for item in data.get(key, []):
                if item.get("id"):
                    target[str(item["id"])] = item
        rules_dir = self.datasheet_directory / "string_rules"
        if rules_dir.exists():
            for path in sorted(rules_dir.glob("*.json")):
                data = json.loads(path.read_text(encoding="utf-8"))
                module_id, inverter_id = data.get("module_id"), data.get("inverter_id")
                if module_id and inverter_id:
                    rules[(str(module_id), str(inverter_id))] = data
        return modules, inverters, rules

    def load_directory(self, directory: str | Path) -> list[dict[str, Any]]:
        root = Path(directory)
        if not root.exists():
            return []
        loaded = []
        for path in sorted(root.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("actions_supported") and not data.get("version"):
                continue
            loaded.append(self.load(data))
        return loaded

    def load(self, source: str | Path | Mapping[str, Any]) -> dict[str, Any]:
        if isinstance(source, Mapping):
            pack = dict(source)
        else:
            pack = json.loads(Path(source).read_text(encoding="utf-8"))
        pack_id = str(pack.get("id") or "").strip()
        version = pack.get("version") or pack.get("versione")
        if not pack_id or not version:
            raise CapabilityPackError("Capability pack senza id/versione")
        for action in pack.get("actions", []):
            alias = str(action.get("name") or "").strip()
            base = str(action.get("base_action") or "").strip()
            handler = self.registry.get(base)
            if not alias or not handler:
                raise CapabilityPackError(f"Azione capability non installabile: {alias or base}")
            self.registry.register(alias, handler)
        if pack.get("regola_rilevamento"):
            for patch in pack.get("patch_set", []):
                action = str(patch.get("action") or "").strip()
                base = self._ACTION_BASES.get(action)
                handler = self.registry.get(base) if base else None
                if action and handler:
                    self.registry.register(action, handler)
        self._packs.append(pack)
        actions = [a["name"] for a in pack.get("actions", [])]
        actions.extend(p.get("action") for p in pack.get("patch_set", []) if p.get("action") in self.registry.names())
        return {"id": pack_id, "version": str(version), "azioni": actions}

    def summary(self) -> list[dict[str, Any]]:
        return [{"id": p["id"], "version": str(p.get("version") or p.get("versione")), "azioni": [a["name"] for a in p.get("actions", [])]} for p in self._packs]

    @staticmethod
    def _xy(item: Mapping[str, Any]) -> tuple[float, float]:
        center = item.get("center")
        if isinstance(center, (list, tuple)) and len(center) >= 2:
            return float(center[0]), float(center[1])
        return float(item.get("x_m", 0)) + float(item.get("width_m", 0)) / 2, float(item.get("y_m", 0)) + float(item.get("length_m", 0)) / 2

    @staticmethod
    def scene_from_fixture(fixture: Mapping[str, Any]) -> dict[str, Any]:
        if "layout_reale" in fixture:
            layout = fixture["layout_reale"]
            strings = layout.get("stringhe") or {}
            result = {"roof": {}, "modules": [], "obstacles": [], "rows": [], "strings": [], "thresholds": {}, "_fixture_id": fixture.get("id")}
            if "moduli_per_stringa" not in strings and "distanza_minima_file_m" in strings:
                result["_real_interrow_ver"] = {"pitch_m": strings["distanza_minima_file_m"], "altezza_tracker_m": strings.get("altezza_dal_suolo_m")}
            elif "moduli_per_stringa" not in strings and "distanza_minima_file_m" in layout.get("struttura_tracker", {}):
                tracker = layout["struttura_tracker"]
                result["_real_interrow_ver"] = {"pitch_m": tracker["distanza_minima_file_m"], "altezza_tracker_m": tracker.get("altezza_dal_suolo_m")}
            elif "moduli_per_stringa" not in strings and "distanza_minima_file_m" in layout:
                result["_real_interrow_ver"] = {"pitch_m": layout["distanza_minima_file_m"], "altezza_tracker_m": layout.get("altezza_dal_suolo_m")}
            if "moduli_per_stringa" in strings:
                result["strings"] = [{"id": "REAL_STRING", "module_count": strings["moduli_per_stringa"]}]
            return result
        roof = fixture.get("roof_bounds") or {}
        scene: dict[str, Any] = {
            "roof": {"width_m": float(roof.get("x_max", 0)) - float(roof.get("x_min", 0)), "length_m": float(roof.get("y_max", 0)) - float(roof.get("y_min", 0))},
            "modules": [], "obstacles": [], "rows": list(fixture.get("rows", [])), "strings": list(fixture.get("strings", [])), "thresholds": dict(fixture.get("thresholds") or {}), "_fixture_id": fixture.get("id"),
        }
        for source, target in ((fixture.get("modules", []), scene["modules"]), (fixture.get("obstacles", []), scene["obstacles"])):
            for item in source:
                item = dict(item)
                bbox = item.pop("bbox", None)
                if bbox:
                    item.update({"center": [float(bbox["x"]) + float(bbox["w"]) / 2, float(bbox["y"]) + float(bbox["h"]) / 2], "width_m": float(bbox["w"]), "length_m": float(bbox["h"])})
                target.append(item)
        return scene

    def detect_and_propose(self, pipeline: PatchPipeline, scene: Mapping[str, Any]) -> list[dict[str, Any]]:
        results = []
        for pack in self._packs:
            rules = list(pack.get("detections", []))
            if not rules and pack.get("regola_rilevamento"):
                declaration = pack["regola_rilevamento"]
                kind = self._ENGINE_TYPES.get(declaration.get("engine"))
                action = next((p.get("action") for p in pack.get("patch_set", []) if p.get("action") in self.registry.names()), None)
                if kind and action:
                    explanation = pack.get("spiegazione") or {}
                    rules = [{"id": pack["id"], "type": kind, "action": action, "why": explanation.get("perche"), "impact": explanation.get("impatto"), "intent": {"source": "capability-pack-2080"}}]
            for rule in rules:
                for intent, evidence in self._detect_rule(rule, scene):
                    intent["action"] = rule["action"]
                    if rule["action"] in {"increase_row_pitch", "add_preview_annotation", "mark_ver_review_required", "request_professional_review"} and "module_id" not in intent and "string_id" not in intent:
                        intent["changes"] = {"review_required": True}
                    proposal = pipeline.preview(pipeline.propose(intent, source=f"capability:{pack['id']}"))
                    status = evidence.pop("status", None)
                    results.append({
                        "capability": pack["id"],
                        "capability_id": pack["id"],
                        "rule": rule["id"],
                        "proposal": proposal,
                        "perche": rule.get("why", "Rilevata una condizione grafica da verificare."),
                        "impatto": rule.get("impact", "Modifica proposta in preview; verificare il progetto."),
                        "evidenza": evidence,
                        **({"status": status} if status else {}),
                        "stato_output": "BOZZA_DA_VALIDARE",
                    })
        return results

    def _detect_rule(self, rule: Mapping[str, Any], scene: Mapping[str, Any]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        kind = rule.get("type")
        if kind == "module_obstacle_overlap":
            found = []
            for module in scene.get("modules", []):
                mb = self._bounds(module)
                for obstacle in scene.get("obstacles", []):
                    ob = self._bounds(obstacle)
                    overlap_x = min(mb[2], ob[2]) - max(mb[0], ob[0])
                    overlap_y = min(mb[3], ob[3]) - max(mb[1], ob[1])
                    if overlap_x > 0 and overlap_y > 0:
                        intent = dict(rule.get("intent") or {})
                        intent.update({"module_id": module["id"], "delta": rule.get("delta", {"x": 0.0, "y": 0.0})})
                        found.append((intent, {"modulo": module["id"], "ostacolo": obstacle["id"], "overlap_area_m2": round(overlap_x * overlap_y, 3)}))
            return found
        if kind == "module_near_obstacle":
            found = []
            for module in scene.get("modules", []):
                for obstacle in scene.get("obstacles", []):
                    mb, ob = self._bounds(module), self._bounds(obstacle)
                    overlap_x = min(mb[2], ob[2]) - max(mb[0], ob[0])
                    overlap_y = min(mb[3], ob[3]) - max(mb[1], ob[1])
                    if overlap_x > 0 and overlap_y > 0:
                        continue
                    gap_x, gap_y = max(mb[0] - ob[2], ob[0] - mb[2], 0), max(mb[1] - ob[3], ob[1] - mb[3], 0)
                    distance = math.hypot(gap_x, gap_y)
                    threshold, threshold_status = self._clearance_threshold(obstacle, scene, rule)
                    if threshold is not None and distance <= threshold:
                        intent = dict(rule.get("intent") or {})
                        intent.update({"module_id": module["id"], "delta": rule.get("delta", {"x": 1.0})})
                        found.append((intent, {"modulo": module["id"], "ostacolo": obstacle["id"], "distanza_m": round(distance, 3), "soglia_m": threshold, "soglia_status": threshold_status}))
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
            real = scene.get("_real_interrow_ver")
            if real:
                intent = dict(rule.get("intent") or {})
                intent.update({"delta": rule.get("delta", {"x": 0.0, "y": 0.0})})
                return [(intent, {"status": "VER_NO_SOGLIA_NORMATIVA_UNICA", "pitch_reale_m": real.get("pitch_m"), "altezza_tracker_m": real.get("altezza_tracker_m")})]
            max_gap = float(rule.get("max_row_gap_m", 2.0))
            found = []
            rows = list(scene.get("rows", []))
            for row in rows:
                if float(row.get("pitch_to_next_m", 0)) < float(row.get("min_pitch_m", 0)):
                    intent = dict(rule.get("intent") or {})
                    intent.update({"row_id": row["id"], "delta": rule.get("delta", {"x": 0.0, "y": 1.0})})
                    found.append((intent, {"row_id": row["id"], "pitch_m": row.get("pitch_to_next_m"), "min_pitch_m": row.get("min_pitch_m"), "pitch_deficit_m": round(float(row.get("min_pitch_m", 0)) - float(row.get("pitch_to_next_m", 0)), 3)}))
            if found:
                return found[:1]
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
            electrical = self._electrical_string_context(scene, strings)
            if electrical:
                return self._detect_electrical_string_imbalance(rule, scene, strings, electrical)
            counts = [int(item.get("module_count", len(item.get("module_ids", item.get("modules", []))))) for item in strings]
            threshold = int((scene.get("thresholds") or {}).get("max_string_module_delta", 0))
            if strings and max(counts) - min(counts) > threshold:
                target = next(item for item, count in zip(strings, counts) if count == min(counts))
                source = next(item for item, count in zip(strings, counts) if count == max(counts))
                intent = dict(rule.get("intent") or {})
                intent.update({"string_id": target["id"], "delta": rule.get("delta", {"x": 0.0, "y": 0.0})})
                return [(intent, {"stringhe": [{"id": item["id"], "moduli": count} for item, count in zip(strings, counts)], "stringa_sbilanciata": source["id"], "stringa_riferimento": target["id"]})]
            return []
        return []

    def _electrical_string_context(self, scene: Mapping[str, Any], strings: list[Mapping[str, Any]]) -> dict[str, Any] | None:
        metadata = scene.get("datasheet") if isinstance(scene.get("datasheet"), Mapping) else {}
        module_id = scene.get("module_id") or metadata.get("module_id")
        inverter_id = scene.get("inverter_id") or metadata.get("inverter_id")
        if not module_id or not inverter_id:
            for item in strings:
                module_id = module_id or item.get("module_id")
                inverter_id = inverter_id or item.get("inverter_id")
        module = self._modules.get(str(module_id)) if module_id else None
        inverter = self._inverters.get(str(inverter_id)) if inverter_id else None
        if not module or not inverter:
            return None
        rule = self._string_rules.get((str(module_id), str(inverter_id)))
        if not rule:
            return None
        return {"module_id": str(module_id), "inverter_id": str(inverter_id), "module": module, "inverter": inverter, "rule": rule}

    @staticmethod
    def _site_tmin(scene: Mapping[str, Any]) -> float | None:
        site = scene.get("site") if isinstance(scene.get("site"), Mapping) else {}
        for key in ("tmin_cella_c", "temperatura_minima_cella_c", "tmin_cell_c"):
            if site.get(key) is not None:
                return float(site[key])
        return None

    def _detect_electrical_string_imbalance(self, rule: Mapping[str, Any], scene: Mapping[str, Any], strings: list[Mapping[str, Any]], context: Mapping[str, Any]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        module, inverter = context["module"], context["inverter"]
        module_vmp = float(module["vmp_v"])
        module_imp = float(module["imp_a"])
        module_isc = float(module["isc_a"])
        n_min = math.ceil(float(inverter["mppt_voltage_min_v"]) / module_vmp)
        n_max = math.floor(float(inverter["mppt_voltage_max_v"]) / module_vmp)
        max_parallel_imp = math.floor(float(inverter["max_current_per_mppt_a"]) / module_imp)
        max_parallel_isc = math.floor(float(inverter["max_short_circuit_current_per_mppt_a"]) / module_isc)
        site_tmin = self._site_tmin(scene)
        groups: dict[str, list[Mapping[str, Any]]] = {}
        unassigned = False
        for item in strings:
            mppt = item.get("mppt_id") or item.get("mppt")
            if mppt is None:
                unassigned = True
            else:
                groups.setdefault(str(mppt), []).append(item)

        def result(subject: Mapping[str, Any], target: Mapping[str, Any] | None, reason: str, values: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
            intent = dict(rule.get("intent") or {})
            intent.update({"string_id": subject["id"], "delta": rule.get("delta", {"x": 0.0, "y": 0.0})})
            evidence = {
                "stringa_sbilanciata": subject["id"],
                "motivo": reason,
                "datasheet_rule": context["rule"].get("id"),
                "module_id": context["module_id"],
                "inverter_id": context["inverter_id"],
                "n_min": n_min,
                "n_max": n_max,
                "max_parallel_imp": max_parallel_imp,
                "max_parallel_isc": max_parallel_isc,
                "tmin_cella_status": "OK_DICHIARATA" if site_tmin is not None else "VER_SITE_TMIN_CELLA_MANCANTE",
                "mppt_assignment_status": "VER_STRINGA_MPPT_MANCANTE" if unassigned else "OK_DICHIARATA",
                "values": values,
            }
            if target is not None:
                evidence["stringa_riferimento"] = target["id"]
            return intent, evidence

        for item in strings:
            count = int(item.get("module_count", len(item.get("module_ids", item.get("modules", [])))))
            if count < n_min or count > n_max:
                return [result(item, None, "NUMERO_MODULI_FUORI_LIMITI_MPPT", {"module_count": count})]
        for mppt_id, group in groups.items():
            counts = [int(item.get("module_count", len(item.get("module_ids", item.get("modules", []))))) for item in group]
            if len(group) >= 2 and len(set(counts)) > 1:
                source = max(group, key=lambda item: int(item.get("module_count", 0)))
                target = min(group, key=lambda item: int(item.get("module_count", 0)))
                return [result(source, target, "MODULI_DIVERSI_SULLO_STESSO_MPPT", {"mppt_id": mppt_id, "module_counts": counts})]
            if len(group) > max_parallel_imp or len(group) > max_parallel_isc:
                return [result(group[0], None, "LIMITE_CORRENTE_PARALLELA_MPPT", {"mppt_id": mppt_id, "parallel_strings": len(group), "imp_totale_a": round(len(group) * module_imp, 3), "isc_totale_a": round(len(group) * module_isc, 3)})]
        return []

    @staticmethod
    def _bounds(item: Mapping[str, Any]) -> tuple[float, float, float, float]:
        if isinstance(item.get("bbox"), Mapping):
            bbox = item["bbox"]
            return float(bbox["x"]), float(bbox["y"]), float(bbox["x"]) + float(bbox["w"]), float(bbox["y"]) + float(bbox["h"])
        cx, cy = CapabilityPackLoader._xy(item)
        width, length = float(item.get("width_m", item.get("w_m", 0))), float(item.get("length_m", item.get("h_m", 0)))
        return cx - width / 2, cy - length / 2, cx + width / 2, cy + length / 2

    def _clearance_threshold(self, obstacle: Mapping[str, Any], scene: Mapping[str, Any], rule: Mapping[str, Any] | None = None) -> tuple[float | None, str]:
        label = str(obstacle.get("id", "")).lower()
        special = any(token in label for token in ("efc", "lucern", "apertura", "impianto", "tecnico"))
        if special:
            entries = [e for e in self._thresholds.get("clearance_sotto_soglia", []) if e.get("soglia", {}).get("valore_numerico") is not None]
            if entries:
                return float(entries[0]["soglia"]["valore_numerico"]), str(entries[0].get("status", "REALE_NORMATIVO"))
        value = (scene.get("thresholds") or {}).get("min_clearance_m")
        if value is not None:
            return float(value), "VER_SOGLIA_SCENA_NON_NORMATIVA"
        legacy_value = (rule or {}).get("min_clearance_m")
        if legacy_value is not None:
            return float(legacy_value), "VER_SOGLIA_PACK_LEGACY"
        return None, "VER_SOGLIA_ASSENTE"


__all__ = ["CapabilityPackError", "CapabilityPackLoader"]
