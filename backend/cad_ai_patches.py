"""Pipeline server-side per patch AI sul modello grafico FV.

Le azioni registrate qui producono sempre una proposta. La scena di lavoro cambia
solo dopo una conferma umana esplicita; non esistono callback che possano bypassare
questo confine.
"""
from __future__ import annotations

import copy
import json
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from html import escape
from typing import Any, Callable, Mapping

from .v27_voice_ai_2080 import guard_graphics_intent


BOZZA = "BOZZA_DA_VALIDARE"
AI_LABEL = "Preparato da AI - DA VALIDARE"


class PatchError(ValueError):
    """Input grafico non applicabile o azione non registrata."""


Handler = Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True)
class PatchProposal:
    patch_id: str
    action: str
    source: str
    patch: dict[str, Any]
    before: dict[str, Any]
    after: dict[str, Any]
    diff: dict[str, Any]
    stato: str = "PROPOSTA_DA_CONFERMA"
    label: str = AI_LABEL
    confirmation_token: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "patch_id": self.patch_id,
            "action": self.action,
            "source": self.source,
            "patch": copy.deepcopy(self.patch),
            "before": copy.deepcopy(self.before),
            "after": copy.deepcopy(self.after),
            "diff": copy.deepcopy(self.diff),
            "stato": self.stato,
            "label": self.label,
            "stato_output": BOZZA,
            "human_gate": "CONFERMA_UMANA_OBBLIGATORIA",
            "confirmation_token": self.confirmation_token,
        }


def _number(value: Any, name: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise PatchError(f"Parametro grafico non numerico: {name}") from exc


def _delta(payload: Mapping[str, Any]) -> dict[str, float]:
    raw = payload.get("delta") or {}
    return {
        axis: _number(raw.get(axis, raw.get({"x": "dx", "y": "dy", "z": "dz"}[axis], 0)), axis)
        for axis in ("x", "y", "z")
    }


def _find(items: list[dict[str, Any]], item_id: Any, kind: str) -> dict[str, Any]:
    for item in items:
        if str(item.get("id")) == str(item_id):
            return item
    raise PatchError(f"{kind} non trovato: {item_id}")


def _move_module(scene: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    module = _find(scene.setdefault("modules", []), payload.get("module_id"), "Modulo")
    delta = _delta(payload)
    center = module.get("center")
    if center is not None:
        module["center"] = [round(_number(value, axis) + delta[axis], 6) for axis, value in zip(("x", "y", "z"), center)]
    else:
        module["x_m"] = round(_number(module.get("x_m", 0), "x") + delta["x"], 6)
        module["y_m"] = round(_number(module.get("y_m", 0), "y") + delta["y"], 6)
        if "z_m" in module or delta["z"]:
            module["z_m"] = round(_number(module.get("z_m", 0), "z") + delta["z"], 6)
    return {"operation": "move_module", "target": module["id"], "delta": delta}


def _rotate_module(scene: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    module = _find(scene.setdefault("modules", []), payload.get("module_id"), "Modulo")
    angle = _number(payload.get("angle_degrees", payload.get("angle", 0)), "angle_degrees")
    module["rotation_degrees"] = round(_number(module.get("rotation_degrees", 0), "rotation_degrees") + angle, 6)
    return {"operation": "rotate_module", "target": module["id"], "angle_degrees": angle}


def _add_module(scene: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    module = copy.deepcopy(payload.get("module"))
    if not isinstance(module, dict) or not module.get("id"):
        raise PatchError("add_module richiede module.id")
    if any(str(item.get("id")) == str(module["id"]) for item in scene.setdefault("modules", [])):
        raise PatchError(f"Modulo già presente: {module['id']}")
    scene["modules"].append(module)
    return {"operation": "add_module", "target": module["id"], "module": module}


def _move_obstacle(scene: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    obstacle = _find(scene.setdefault("obstacles", []), payload.get("obstacle_id"), "Ostacolo")
    delta = _delta(payload)
    center = obstacle.get("center")
    if center is not None:
        obstacle["center"] = [round(_number(value, axis) + delta[axis], 6) for axis, value in zip(("x", "y", "z"), center)]
    else:
        obstacle["x_m"] = round(_number(obstacle.get("x_m", 0), "x") + delta["x"], 6)
        obstacle["y_m"] = round(_number(obstacle.get("y_m", 0), "y") + delta["y"], 6)
    return {"operation": "move_obstacle", "target": obstacle["id"], "delta": delta}


def _add_obstacle(scene: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    obstacle = copy.deepcopy(payload.get("obstacle"))
    if not isinstance(obstacle, dict) or not obstacle.get("id"):
        raise PatchError("add_obstacle richiede obstacle.id")
    if any(str(item.get("id")) == str(obstacle["id"]) for item in scene.setdefault("obstacles", [])):
        raise PatchError(f"Ostacolo già presente: {obstacle['id']}")
    scene["obstacles"].append(obstacle)
    return {"operation": "add_obstacle", "target": obstacle["id"], "obstacle": obstacle}


def _move_string(scene: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    string = _find(scene.setdefault("strings", []), payload.get("string_id"), "Stringa")
    delta = _delta(payload)
    if "center" in string:
        string["center"] = [round(_number(value, axis) + delta[axis], 6) for axis, value in zip(("x", "y", "z"), string["center"])]
    else:
        string["offset_x_m"] = round(_number(string.get("offset_x_m", 0), "x") + delta["x"], 6)
        string["offset_y_m"] = round(_number(string.get("offset_y_m", 0), "y") + delta["y"], 6)
    return {"operation": "move_string", "target": string["id"], "delta": delta}


def _change_roof(scene: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    changes = payload.get("changes") or {}
    if not isinstance(changes, dict) or not changes:
        raise PatchError("change_roof richiede changes")
    roof = scene.setdefault("roof", {})
    previous = {key: roof.get(key) for key in changes}
    roof.update(copy.deepcopy(changes))
    return {"operation": "change_roof", "changes": copy.deepcopy(changes), "previous": previous}


class GraphicsActionRegistry:
    def __init__(self) -> None:
        self._handlers: dict[str, Handler] = {}

    def register(self, action: str, handler: Handler) -> None:
        key = str(action).strip().lower()
        if not key or key in {"firma", "invia", "deposita"}:
            raise PatchError("Azione non grafica o nome non valido")
        self._handlers[key] = handler

    def get(self, action: str) -> Handler | None:
        return self._handlers.get(str(action).strip().lower())

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._handlers))


def default_registry() -> GraphicsActionRegistry:
    registry = GraphicsActionRegistry()
    for name, handler in {
        "move_module": _move_module,
        "sposta_modulo": _move_module,
        "rotate_module": _rotate_module,
        "ruota_modulo": _rotate_module,
        "add_module": _add_module,
        "aggiungi_modulo": _add_module,
        "move_obstacle": _move_obstacle,
        "sposta_ostacolo": _move_obstacle,
        "add_obstacle": _add_obstacle,
        "aggiungi_ostacolo": _add_obstacle,
        "move_string": _move_string,
        "sposta_stringa": _move_string,
        "change_roof": _change_roof,
        "cambia_falda": _change_roof,
    }.items():
        registry.register(name, handler)
    return registry


def _scene_diff(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    changed: dict[str, Any] = {}
    for key in sorted(set(before) | set(after)):
        if before.get(key) != after.get(key):
            changed[key] = {"prima": copy.deepcopy(before.get(key)), "dopo": copy.deepcopy(after.get(key))}
    return changed


class PatchPipeline:
    """One mandatory proposal -> preview -> confirm -> apply pipeline."""

    def __init__(self, scene: dict[str, Any], *, registry: GraphicsActionRegistry | None = None, audit_callback: Callable[[dict[str, Any]], Any] | None = None, audit_session: Any = None, actor_user_id: int | None = None, entity_id: int = 0) -> None:
        self.scene = copy.deepcopy(scene)
        self.registry = registry or default_registry()
        self.audit_callback = audit_callback
        self.audit_session = audit_session
        self.actor_user_id = actor_user_id
        self.entity_id = entity_id
        self.proposals: dict[str, PatchProposal] = {}
        self.confirmed: set[str] = set()
        self.history: list[tuple[dict[str, Any], dict[str, Any], str]] = []
        self.history_index = 0
        self.audit_log: list[dict[str, Any]] = []

    def _audit(self, action: str, payload: dict[str, Any]) -> None:
        record = {"timestamp": datetime.now(timezone.utc).isoformat(), "azione": action, "payload": copy.deepcopy(payload), "stato_output": BOZZA, "label": AI_LABEL}
        self.audit_log.append(record)
        if self.audit_callback:
            self.audit_callback(copy.deepcopy(record))
        if self.audit_session is not None:
            from .audit import audit_event
            audit_event(self.audit_session, "CadPatch", self.entity_id, action, self.actor_user_id, record)

    def propose(self, intent: Mapping[str, Any], *, source: str = "testo") -> PatchProposal:
        payload = dict(intent)
        guard = guard_graphics_intent(payload)
        if not guard["accepted"]:
            raise PatchError(f"INTENT_BLOCCATO: {','.join(guard['blocked_terms'])}")
        action = str(payload.get("action") or payload.get("operation") or "").strip().lower()
        handler = self.registry.get(action)
        if handler is None:
            raise PatchError(f"Azione non registrata: {action}")
        before = copy.deepcopy(self.scene)
        after = copy.deepcopy(self.scene)
        patch = handler(after, payload)
        proposal = PatchProposal(str(uuid.uuid4()), action, source, patch, before, after, _scene_diff(before, after), confirmation_token=secrets.token_urlsafe(24))
        self.proposals[proposal.patch_id] = proposal
        self._audit("PATCH_PROPOSTA", {"patch_id": proposal.patch_id, "action": action, "source": source, "diff": proposal.diff})
        return proposal

    def preview(self, proposal: PatchProposal | str) -> dict[str, Any]:
        item = self.proposals[proposal] if isinstance(proposal, str) else proposal
        return item.as_dict() | {"preview": True, "applied": False}

    def confirm(self, proposal: PatchProposal | str, *, actor: str, confirmation_token: str, confirmation: str = "CONFERMO_PREVIEW_GRAFICA") -> dict[str, Any]:
        item = self.proposals[proposal] if isinstance(proposal, str) else proposal
        if not actor.strip() or confirmation != "CONFERMO_PREVIEW_GRAFICA" or not secrets.compare_digest(confirmation_token, item.confirmation_token):
            raise PatchError("Conferma umana esplicita o token preview non valido")
        self.confirmed.add(item.patch_id)
        self._audit("PATCH_CONFERMATA_UMANO", {"patch_id": item.patch_id, "actor": actor, "confirmation": confirmation})
        return {"patch_id": item.patch_id, "stato": "CONFERMATA_DA_UMANO", "human_gate": "OK", "label": AI_LABEL, "stato_output": BOZZA}

    def apply(self, proposal: PatchProposal | str) -> dict[str, Any]:
        item = self.proposals[proposal] if isinstance(proposal, str) else proposal
        if item.patch_id not in self.confirmed:
            raise PatchError("APPLY_BLOCCATO: manca conferma umana")
        if self.history_index < len(self.history):
            self.history = self.history[:self.history_index]
        self.history.append((copy.deepcopy(self.scene), copy.deepcopy(item.after), item.patch_id))
        self.scene = copy.deepcopy(item.after)
        self.history_index += 1
        self._audit("PATCH_APPLICATA", {"patch_id": item.patch_id, "action": item.action, "diff": item.diff, "atto": "modifica grafica confermata dall'umano"})
        return {"patch_id": item.patch_id, "stato": "APPLICATA_IN_SCENA", "scene": copy.deepcopy(self.scene), "diff": item.diff, "label": AI_LABEL, "stato_output": BOZZA}

    def undo(self) -> dict[str, Any]:
        if self.history_index == 0:
            raise PatchError("UNDO_NON_DISPONIBILE")
        before, _after, patch_id = self.history[self.history_index - 1]
        self.scene = copy.deepcopy(before)
        self.history_index -= 1
        self._audit("PATCH_UNDO", {"patch_id": patch_id})
        return {"stato": "UNDO_APPLICATO", "patch_id": patch_id, "scene": copy.deepcopy(self.scene), "stato_output": BOZZA}

    def redo(self) -> dict[str, Any]:
        if self.history_index >= len(self.history):
            raise PatchError("REDO_NON_DISPONIBILE")
        _before, after, patch_id = self.history[self.history_index]
        self.scene = copy.deepcopy(after)
        self.history_index += 1
        self._audit("PATCH_REDO", {"patch_id": patch_id})
        return {"stato": "REDO_APPLICATO", "patch_id": patch_id, "scene": copy.deepcopy(self.scene), "stato_output": BOZZA}

    def register_action(self, action: str, handler: Handler) -> None:
        """Register a new capability; it still can only run through propose/apply."""
        self.registry.register(action, handler)


def render_patch_diff_html(proposal: PatchProposal) -> str:
    """Server-rendered, inspectable preview/diff for the real scene model."""
    before = json.dumps(proposal.before, ensure_ascii=False)
    after = json.dumps(proposal.after, ensure_ascii=False)
    diff = json.dumps(proposal.diff, ensure_ascii=False)
    return f'''<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Preview patch CAD</title><style>body{{font:14px system-ui;margin:24px;background:#f5f7f8;color:#172026}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}section{{background:white;border:1px solid #d9e0e4;padding:14px}}pre{{white-space:pre-wrap;max-height:360px;overflow:auto}}svg{{width:100%;height:220px;background:#edf3f4;border:1px solid #cad7da}}.module{{fill:#228fbd;stroke:#124b65}}.obstacle{{fill:#d97928;stroke:#7b3d0b}}</style></head><body data-patch-id="{escape(proposal.patch_id)}" data-stato="{BOZZA}"><h1>{AI_LABEL}</h1><p id="patch-state">PROPOSTA · CONFERMA UMANA OBBLIGATORIA · azione {escape(proposal.action)}</p><div class="grid"><section><h2>Prima</h2><svg id="before" data-scene="before">{_scene_svg(proposal.before)}</svg></section><section><h2>Dopo · preview</h2><svg id="after" data-scene="after">{_scene_svg(proposal.after)}</svg></section></div><section><h2>Diff strutturale</h2><pre id="diff">{escape(diff)}</pre></section><script type="application/json" id="scene-before">{escape(before)}</script><script type="application/json" id="scene-after">{escape(after)}</script></body></html>'''


def _scene_svg(scene: dict[str, Any]) -> str:
    roof = scene.get("roof") or {}
    width = max(float(roof.get("width_m", 20)), 1)
    length = max(float(roof.get("length_m", 20)), 1)
    scale = min(520 / width, 180 / length)
    parts = [f'<rect x="0" y="0" width="{width * scale:.1f}" height="{length * scale:.1f}" fill="#dfeaec" stroke="#4f6972"/>']
    for item, cls in ((scene.get("modules", []), "module"), (scene.get("obstacles", []), "obstacle")):
        for entry in item:
            center = entry.get("center") or [float(entry.get("x_m", 0)) + float(entry.get("width_m", 0)) / 2, float(entry.get("y_m", 0)) + float(entry.get("length_m", 0)) / 2, 0]
            x, y = float(center[0]) * scale, float(center[1]) * scale
            w, h = max(float(entry.get("width_m", 1)) * scale, 2), max(float(entry.get("length_m", 1)) * scale, 2)
            parts.append(f'<rect class="{cls}" data-scene-id="{escape(str(entry.get("id")))}" x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}"/>')
    return "".join(parts)


__all__ = ["AI_LABEL", "BOZZA", "GraphicsActionRegistry", "PatchError", "PatchPipeline", "PatchProposal", "default_registry", "render_patch_diff_html"]
