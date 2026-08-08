"""Server-side V27 voice adapter and graphics-preview boundary.

The provider transport is injectable so tests never reach the network. The
default transport is deliberately a guarded boundary: a production websocket
transport can be supplied by deployment code without putting credentials or
provider logic in the browser. No function in this module sends, signs, or
deposits anything.
"""
from __future__ import annotations

import copy
import json
import os
from base64 import b64encode
from typing import Any, Callable, Mapping

from .v27_voice_ai_2080 import guard_graphics_intent, route_voice_request


OPENAI_API_KEY_ENV = "OPENAI_API_KEY"
OPENAI_PROVIDER_ID = "openai_realtime_2"
OPENAI_MODEL = "GPT-Realtime-2"
AI_DISCLOSURE = (
    "Stai interagendo con un sistema di intelligenza artificiale. "
    "Le azioni vocali modificano solo una preview grafica e richiedono validazione umana."
)
BOZZA_STATUS = "BOZZA_DA_VALIDARE"


class ProviderNotConfigured(RuntimeError):
    """Raised only when a deployment tries to use the real transport unconfigured."""


def _openai_realtime_transport(
    input_value: Any,
    api_key: str,
    model: str,
    context: Mapping[str, Any],
) -> dict[str, Any]:
    """One-turn server-side WebSocket call to the OpenAI Realtime API.

    The browser never receives this key. The model is instructed to return a
    small JSON object so the structured intent can be guarded independently of
    the natural-language transcript.
    """
    try:
        from websockets.sync.client import connect
    except ImportError as exc:  # pragma: no cover - deployment dependency
        raise ProviderNotConfigured("Installa websockets per attivare OpenAI Realtime.") from exc

    url = os.environ.get("OPENAI_REALTIME_URL", "wss://api.openai.com/v1/realtime")
    instructions = (
        "Sei il provider vocale grafico Vivergia. Restituisci SOLO JSON valido con "
        "le chiavi transcript e intent. intent deve contenere action e solo azioni "
        "grafiche preview: highlight_roof_plane, move_module, generate_variants. "
        "Non proporre firma, invio, deposito o pagamento."
    )
    with connect(
        f"{url}?model={model}",
        additional_headers={"Authorization": f"Bearer {api_key}", "OpenAI-Beta": "realtime=v1"},
        open_timeout=30,
    ) as socket:
        socket.send(json.dumps({"type": "session.update", "session": {"instructions": instructions}}))
        if isinstance(input_value, (bytes, bytearray)):
            socket.send(json.dumps({
                "type": "input_audio_buffer.append",
                "audio": b64encode(bytes(input_value)).decode("ascii"),
            }))
            socket.send(json.dumps({"type": "input_audio_buffer.commit"}))
        else:
            socket.send(json.dumps({
                "type": "conversation.item.create",
                "item": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": str(input_value)}]},
            }))
        socket.send(json.dumps({"type": "response.create", "response": {"modalities": ["text"]}}))

        for _ in range(100):
            event = json.loads(socket.recv())
            if event.get("type") == "response.done":
                text = _response_text(event)
                try:
                    parsed = json.loads(text)
                except (TypeError, json.JSONDecodeError) as exc:
                    raise ProviderNotConfigured("OpenAI Realtime non ha restituito JSON intent valido.") from exc
                return parsed
            if event.get("type") == "error":
                raise ProviderNotConfigured(f"OpenAI Realtime error: {event.get('error', event)}")
    raise ProviderNotConfigured("OpenAI Realtime non ha restituito una risposta entro il limite eventi.")


def _response_text(event: Mapping[str, Any]) -> str:
    output = event.get("response", {}).get("output", [])
    chunks: list[str] = []
    for item in output:
        for content in item.get("content", []):
            if content.get("type") in {"text", "output_text"} and content.get("text"):
                chunks.append(str(content["text"]))
    return "".join(chunks).strip()


class OpenAIRealtimeAdapter:
    """Provider adapter with an explicit server-side transport seam.

    ``transport`` receives input, the secret, model and context and must return
    ``{"transcript": str, "intent": dict}``. It is injected in tests and can be
    backed by the deployment's OpenAI Realtime websocket client in production.
    """

    def __init__(
        self,
        *,
        env: Mapping[str, str] | None = None,
        transport: Callable[[Any, str, str, Mapping[str, Any]], Mapping[str, Any]] | None = None,
    ) -> None:
        self._env = env if env is not None else os.environ
        self._transport = transport or _openai_realtime_transport

    @property
    def active(self) -> bool:
        return bool(self._env.get(OPENAI_API_KEY_ENV))

    def status(self) -> dict[str, Any]:
        return {
            "provider": OPENAI_PROVIDER_ID,
            "model": OPENAI_MODEL,
            "stato": "ATTIVO" if self.active else "NON_ATTIVO_CREDENZIALE_ASSENTE",
            "env_var": OPENAI_API_KEY_ENV,
            "server_side": True,
            "rete_abilitata": False,
        }

    def process(
        self,
        audio_or_text: Any,
        *,
        scene: dict[str, Any] | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run provider extraction and return a preview-only graphics envelope."""
        context = dict(context or {})
        if not self.active:
            return {
                **self.status(),
                "accepted": False,
                "called": False,
                "stato_output": BOZZA_STATUS,
                "ai_disclosure": AI_DISCLOSURE,
                "reason": "CREDENZIALE_PROVIDER_ASSENTE",
            }

        provider_result = dict(
            self._transport(audio_or_text, str(self._env[OPENAI_API_KEY_ENV]), OPENAI_MODEL, context)
        )
        transcript = str(provider_result.get("transcript") or "")
        transcript_route = route_voice_request(transcript, dict(context))
        final_intent = provider_result.get("intent")
        if final_intent is None:
            final_intent = {"action": "graphics_request", "text": transcript}
        intent_guard = guard_graphics_intent(final_intent)
        if not intent_guard["accepted"]:
            return {
                **self.status(),
                "accepted": False,
                "called": True,
                "transcript": transcript,
                "transcript_route": transcript_route,
                "intent": final_intent,
                "intent_guard": intent_guard,
                "stato_output": BOZZA_STATUS,
                "preview_only": True,
                "ai_disclosure": AI_DISCLOSURE,
            }

        preview = apply_graphics_preview(scene, final_intent)
        return {
            **self.status(),
            "accepted": True,
            "called": True,
            "transcript": transcript,
            "transcript_route": transcript_route,
            "intent": final_intent,
            "intent_guard": intent_guard,
            "preview": preview,
            "stato_output": BOZZA_STATUS,
            "preview_only": True,
            "human_gate": "DA_VALIDARE",
            "ai_disclosure": AI_DISCLOSURE,
            "real_send": False,
        }


def apply_graphics_preview(scene: dict[str, Any] | None, intent: Any) -> dict[str, Any]:
    """Apply only a reversible, serializable graphics patch to a scene copy."""
    guard = guard_graphics_intent(intent)
    if not guard["accepted"]:
        return {
            "stato": "BLOCCATO_FUORI_PERIMETRO",
            "preview_only": True,
            "intent_guard": guard,
            "stato_output": BOZZA_STATUS,
        }

    payload = dict(intent) if isinstance(intent, dict) else {"action": str(intent)}
    action = str(payload.get("action") or payload.get("operation") or "graphics_request").lower()
    patches: dict[str, Any] = {
        "highlight_roof_plane": {
            "operation": "highlight_roof_plane",
            "target": payload.get("target") or payload.get("falda") or "falda",
        },
        "evidenzia_falda": {
            "operation": "highlight_roof_plane",
            "target": payload.get("target") or payload.get("falda") or "falda",
        },
        "move_module": {
            "operation": "move_module",
            "module_id": payload.get("module_id"),
            "delta": payload.get("delta") or {},
        },
        "sposta_modulo": {
            "operation": "move_module",
            "module_id": payload.get("module_id"),
            "delta": payload.get("delta") or {},
        },
        "generate_variants": {
            "operation": "generate_variants",
            "variants": payload.get("variants") or ["A", "B", "C"],
        },
        "variante": {
            "operation": "generate_variants",
            "variants": payload.get("variants") or ["A", "B", "C"],
        },
    }
    patch = patches.get(action, {"operation": "graphics_request", "details": payload})
    preview_scene = copy.deepcopy(scene) if scene is not None else {"modules": [], "obstacles": []}
    preview_scene["preview_patch"] = patch
    preview_scene["preview_only"] = True
    preview_scene["status"] = BOZZA_STATUS
    return {
        "stato": BOZZA_STATUS,
        "preview_only": True,
        "final": False,
        "human_gate": "DA_VALIDARE",
        "intent": payload,
        "patch": patch,
        "scene": preview_scene,
        "ai_disclosure": AI_DISCLOSURE,
    }


__all__ = [
    "AI_DISCLOSURE",
    "BOZZA_STATUS",
    "OPENAI_API_KEY_ENV",
    "OpenAIRealtimeAdapter",
    "apply_graphics_preview",
]
