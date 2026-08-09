"""Sessione editor CAD collegata alla pipeline patch obbligatoria."""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from disegni.modello_3d import _frame_scene, build_scene
from disegni.three_production import _production_html

from .cad_ai_patches import PatchPipeline, PatchProposal
from .cad_capabilities import CapabilityPackLoader
from .cad_scene_assets import resolve_podenzano_glb, resolve_pontecorvo_glb, resolve_via_bidone_gltf


def _editor_scene() -> dict[str, Any]:
    layout = {
        "source": "D4 layout generator runtime",
        "segments": [{
            "id": "PODENZANO-R1", "pitch_degrees": 20, "azimuth_degrees": 180,
            "roof_width_m": 24, "roof_length_m": 16,
            "modules": [
                {"id": "POD-M1", "x_m": 1, "y_m": 1, "width_m": 1.1, "length_m": 1.7},
                {"id": "POD-M2", "x_m": 3, "y_m": 1, "width_m": 1.1, "length_m": 1.7},
            ],
            "obstacles_m": [{"id": "POD-OSTACOLO-1", "x_m": 10, "y_m": 7, "width_m": 1, "length_m": 1, "height_m": .45}],
        }],
    }
    scene = build_scene(layout, 44.95, 9.68)
    scene["site"] = "Podenzano"
    scene.update({
        "module_id": "seraphim_srp_620_btz_bg",
        "inverter_id": "huawei_sun2000_330ktl_h1",
        "strings": [
            {"id": "POD-S1", "module_count": 24, "mppt_id": "MPPT-1"},
            {"id": "POD-S2", "module_count": 18, "mppt_id": "MPPT-1"},
        ],
    })
    return scene


class CadEditorSession:
    def __init__(self) -> None:
        self.assets = {"podenzano": resolve_podenzano_glb(), "pontecorvo": resolve_pontecorvo_glb(), "via-bidone": resolve_via_bidone_gltf()}
        self.asset = self.assets["podenzano"]
        self.pipeline = PatchPipeline(_editor_scene())
        self.capability_loader = CapabilityPackLoader(self.pipeline.registry)
        capability_root = Path(__file__).resolve().parents[1] / "dati" / "capability-packs"
        self.capability_loader.load_directory(capability_root)
        self.capability_loader.load_directory(capability_root / "2080")
        self._audited = 0

    @property
    def scene(self) -> dict[str, Any]:
        return copy.deepcopy(self.pipeline.scene)

    def propose(self, intent: dict[str, Any], source: str = "testo") -> dict[str, Any]:
        return self.pipeline.preview(self.pipeline.propose(intent, source=source))

    def confirm_apply(self, patch_id: str, actor: str, confirmation_token: str) -> dict[str, Any]:
        self.pipeline.confirm(patch_id, actor=actor, confirmation_token=confirmation_token)
        return self.pipeline.apply(patch_id)

    def proactive_proposals(self) -> list[dict[str, Any]]:
        return self.capability_loader.detect_and_propose(self.pipeline, self.pipeline.scene)

    def capability_summary(self) -> list[dict[str, Any]]:
        return self.capability_loader.summary()

    def undo(self) -> dict[str, Any]:
        return self.pipeline.undo()

    def redo(self) -> dict[str, Any]:
        return self.pipeline.redo()

    def scene_html(self, site: str = "podenzano") -> str:
        frames = [_frame_scene(self.pipeline.scene, "2026-06-21", hour) for hour in (9, 12, 15)]
        asset = dict(self.assets.get(site.lower(), self.asset))
        asset["site"] = site.lower() if site.lower() in self.assets else "podenzano"
        if asset.get("stato") == "REALE_DISPONIBILE":
            extension = "gltf" if asset["site"] == "via-bidone" else "glb"
            asset["url"] = f"/portal/cad-editor/assets/{asset['site']}.{extension}"
        return _production_html(self.pipeline.scene, frames, real_asset=asset)

    def new_audit_records(self) -> list[dict[str, Any]]:
        records = self.pipeline.audit_log[self._audited:]
        self._audited = len(self.pipeline.audit_log)
        return copy.deepcopy(records)


__all__ = ["CadEditorSession"]
