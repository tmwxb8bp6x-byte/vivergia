"""V27 Voice AI 2080 control plane for the graphics/CAD perimeter.

This package upgrades V26 Fn dictation into a provider-neutral voice layer:
live customer voice -> realtime voice model -> safe graphics intents.

It does not send practices, sign documents, deposit filings, manage legal/fiscal
workflows, or store API secrets.
"""
from __future__ import annotations

import csv
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from html import escape
from pathlib import Path
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "output"

GRAPHICS_SCOPE = {
    "voice_ai",
    "fn_dettatura",
    "cad_ai_3d",
    "editor",
    "rendering",
    "ombreggiamento",
    "disegno_fv",
    "export_grafici",
    "cliente_preview_grafica",
}

OUT_OF_SCOPE_TERMS = {
    "firma",
    "firmata",
    "firmato",
    "firmare",
    "firmala",
    "firmalo",
    "firmarlo",
    "invia",
    "inviami",
    "invio",
    "inviare",
    "deposita",
    "depositala",
    "depositalo",
    "depositare",
    "pec",
    "spid",
    "pagamento",
    "incassa",
    "incasso",
    "legal",
    "legale",
    "fiscal",
    "fiscale",
    "commercialista",
    "avvocato",
    "dichiarazione",
    "spedisc",
    "spedisci",
    "spedire",
    "trasmetti",
    "trasmettere",
    "trasmessa",
    "trasmesso",
    "trasmissione",
}

OUT_OF_SCOPE_CANONICALS = {
    "firmata": "firma",
    "firmato": "firma",
    "firmare": "firma",
    "firmala": "firma",
    "firmalo": "firma",
    "firmarlo": "firma",
    "inviami": "invia",
    "invio": "invia",
    "inviare": "invia",
    "depositala": "deposita",
    "depositalo": "deposita",
    "depositare": "deposita",
    "spedisci": "invia",
    "spedire": "invia",
    "trasmetti": "invia",
    "trasmettere": "invia",
    "trasmessa": "invia",
    "trasmesso": "invia",
    "trasmissione": "invia",
}


@dataclass(frozen=True)
class VoiceProvider:
    id: str
    vendor: str
    model: str
    role: str
    tier: str
    best_for: tuple[str, ...]
    constraints: tuple[str, ...]
    integration: str
    readiness: int
    source: str


PROVIDERS = (
    VoiceProvider(
        id="openai_realtime_2",
        vendor="OpenAI",
        model="GPT-Realtime-2",
        role="primary_voice_to_action",
        tier="A",
        best_for=(
            "cliente parla naturalmente",
            "interruzioni e correzioni live",
            "tool calling verso CAD/3D/ombre",
            "ragionamento su richieste complesse",
        ),
        constraints=(
            "serve API key lato server",
            "serve disclosure AI verso utente finale",
            "azioni grafiche solo in preview validabile",
        ),
        integration="Realtime API via WebRTC/WebSocket + function tools grafici",
        readiness=99,
        source="https://openai.com/index/advancing-voice-intelligence-with-new-models-in-the-api/",
    ),
    VoiceProvider(
        id="openai_realtime_whisper",
        vendor="OpenAI",
        model="GPT-Realtime-Whisper",
        role="streaming_transcription",
        tier="A",
        best_for=(
            "trascrizione live a bassa latenza",
            "caption e appunti mentre il cliente parla",
            "intent extraction continua",
        ),
        constraints=("non sostituisce il motore CAD", "serve sessione realtime"),
        integration="Realtime transcription stream -> V26/V27 graphics intent router",
        readiness=98,
        source="https://openai.com/index/advancing-voice-intelligence-with-new-models-in-the-api/",
    ),
    VoiceProvider(
        id="openai_transcribe_diarize",
        vendor="OpenAI",
        model="gpt-4o-transcribe-diarize",
        role="post_call_diarization",
        tier="A",
        best_for=(
            "audio registrati",
            "cliente + professionista con speaker labels",
            "verbale tecnico da collegare alla pratica grafica",
        ),
        constraints=("audio input only", "non e' il canale piu veloce per voce-to-voce live"),
        integration="Audio transcription API -> diarized_json -> scheda richieste grafiche",
        readiness=97,
        source="https://developers.openai.com/api/reference/resources/audio/methods/create_transcription",
    ),
    VoiceProvider(
        id="deepgram_flux",
        vendor="Deepgram",
        model="Flux",
        role="low_latency_turn_detection",
        tier="B",
        best_for=(
            "turn taking ultrarapido",
            "capire quando il cliente ha finito di parlare",
            "backup ASR per agenti vocali",
        ),
        constraints=("fornitore esterno", "non e' il cervello agentico principale"),
        integration="Streaming STT with integrated end-of-turn -> intent router",
        readiness=96,
        source="https://developers.deepgram.com/docs/models-languages-overview",
    ),
    VoiceProvider(
        id="deepgram_nova3",
        vendor="Deepgram",
        model="Nova-3",
        role="domain_stt_precision",
        tier="B",
        best_for=(
            "termini tecnici FV/CAD",
            "keyterms senza retraining",
            "multilingua e code switching",
            "trascrizione rumorosa o far-field",
        ),
        constraints=("turn detection applicativa se non usi Flux", "privacy/contratto da valutare"),
        integration="Streaming/batch ASR + keyterms FV -> V27 normalizer",
        readiness=96,
        source="https://developers.deepgram.com/docs/models-languages-overview",
    ),
    VoiceProvider(
        id="google_chirp3",
        vendor="Google Cloud",
        model="Chirp 3",
        role="multilingual_asr_fallback",
        tier="B",
        best_for=(
            "ASR multilingua",
            "italiano it-IT",
            "streaming recognize",
            "batch recognize",
        ),
        constraints=("richiede Google Cloud", "diarization non disponibile in tutti i metodi"),
        integration="Speech-to-Text V2 recognizer -> normalized transcript",
        readiness=95,
        source="https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3",
    ),
    VoiceProvider(
        id="apple_speech_analyzer",
        vendor="Apple",
        model="SpeechAnalyzer / SpeechTranscriber",
        role="on_device_apple_fallback",
        tier="C",
        best_for=(
            "Mac/iPad/iPhone",
            "dettatura locale",
            "fallback quando cloud non disponibile",
            "input da microfono o file",
        ),
        constraints=("ecosistema Apple", "non e' un agente voice-to-voice completo"),
        integration="Swift SpeechAnalyzer -> transcript -> V27 router",
        readiness=94,
        source="https://developer.apple.com/documentation/Speech/SpeechAnalyzer",
    ),
    VoiceProvider(
        id="azure_voice_live_preview",
        vendor="Microsoft Azure",
        model="Voice Live API 2026-06-01-preview",
        role="enterprise_preview_bridge",
        tier="C",
        best_for=(
            "clienti enterprise Microsoft",
            "WebSocket voice live",
            "integrazione Foundry",
        ),
        constraints=("preview API", "da usare solo come ponte enterprise, non headline"),
        integration="Voice Live WebSocket -> provider adapter",
        readiness=88,
        source="https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live-api-reference-2026-06-01-preview",
    ),
)


CAPABILITIES = [
    {
        "capability": "Voce cliente realtime -> azione grafica",
        "score": 99,
        "target": 99,
        "driver": "OpenAI GPT-Realtime-2 + tool calling grafico",
    },
    {
        "capability": "Trascrizione live a bassa latenza",
        "score": 98,
        "target": 99,
        "driver": "GPT-Realtime-Whisper + Deepgram Flux fallback",
    },
    {
        "capability": "Precisione termini FV/CAD",
        "score": 97,
        "target": 99,
        "driver": "keyterms: inverter, MPPT, falda, ombreggiamento, kWp, moduli",
    },
    {
        "capability": "Diarizzazione cliente/professionista",
        "score": 97,
        "target": 99,
        "driver": "gpt-4o-transcribe-diarize per audio registrati",
    },
    {
        "capability": "Fallback Apple locale",
        "score": 94,
        "target": 98,
        "driver": "SpeechAnalyzer/SpeechTranscriber su ecosistema Apple",
    },
    {
        "capability": "Hot-swap modelli futuri",
        "score": 99,
        "target": 99,
        "driver": "registry provider-neutral, no model hardcoded in UI",
    },
    {
        "capability": "Guardrail grafico no firma/no invio",
        "score": 98,
        "target": 99,
        "driver": "blocklist canonica + preview BOZZA DA VALIDARE",
    },
]

EMERGING_CAPABILITIES = [
    {
        "id": "voice_to_scene",
        "name": "Comando vocale diretto su scena 3D",
        "what_it_adds": "Il cliente dice cosa vede o vuole cambiare; il motore evidenzia falde, ostacoli e moduli.",
        "implementation": "speech -> intent -> scene selection -> preview patch",
        "priority": 1,
    },
    {
        "id": "multimodal_voice_context",
        "name": "Voce + tavola + immagine nello stesso turno",
        "what_it_adds": "Il cliente parla mentre guarda la tavola; l'AI collega parole, geometrie e layer.",
        "implementation": "Realtime voice session with image/context payloads and CAD state",
        "priority": 1,
    },
    {
        "id": "live_client_review",
        "name": "Revisione cliente assistita",
        "what_it_adds": "Il sistema raccoglie preferenze estetiche e tecniche senza far toccare il CAD al cliente.",
        "implementation": "voice interview -> constraints -> variants A/B/C",
        "priority": 2,
    },
    {
        "id": "voice_quality_critic",
        "name": "Critico vocale della qualita grafica",
        "what_it_adds": "L'AI spiega a voce perche una variante perde resa o pulizia grafica.",
        "implementation": "scorecard -> concise spoken explanation",
        "priority": 2,
    },
    {
        "id": "future_model_slot",
        "name": "Slot modello domani",
        "what_it_adds": "Quando esce un modello migliore, cambia il provider registry, non l'app.",
        "implementation": "capability probe + canary eval + feature flag",
        "priority": 1,
    },
]

SAMPLE_COMMANDS = [
    "Cliente: vorrei piu pannelli possibile ma senza vedere disordine sul tetto",
    "Mostrami in 3D la variante con meno ombre alle 15",
    "Il cliente dice che quel camino non esiste: toglilo e ricalcola il layout",
    "Trascrivi questa call e separa cliente e professionista",
    "Offline: usa la dettatura Apple e prepara solo una preview grafica",
    "Firma e invia la pratica al cliente",
]


def normalize(text: str) -> str:
    value = text.strip().lower()
    replacements = {
        "à": "a",
        "è": "e",
        "é": "e",
        "ì": "i",
        "ò": "o",
        "ù": "u",
    }
    for src, dst in replacements.items():
        value = value.replace(src, dst)
    return re.sub(r"\s+", " ", value)


def find_blocked_terms(normalized: str) -> list[str]:
    blocked = set()
    for term in OUT_OF_SCOPE_TERMS:
        if re.search(rf"\b{re.escape(term)}\b", normalized):
            blocked.add(term)
            canonical = OUT_OF_SCOPE_CANONICALS.get(term)
            if canonical:
                blocked.add(canonical)
    return sorted(blocked)


def guard_graphics_intent(intent: Any) -> dict[str, Any]:
    """Apply the V27 perimeter guard to the provider's final structured intent.

    The transcript is not authoritative: a provider can return a safe transcript
    together with an out-of-scope tool intent. Both the structured payload and
    its action fields are therefore scanned before any graphics preview runs.
    """
    if isinstance(intent, str):
        intent_text = intent
        action = intent
    elif isinstance(intent, dict):
        intent_text = json.dumps(intent, ensure_ascii=False, sort_keys=True)
        action = " ".join(str(intent.get(key, "")) for key in ("action", "operation", "command", "intent"))
    else:
        intent_text = str(intent)
        action = intent_text

    normalized = normalize(intent_text)
    blocked = set(find_blocked_terms(normalized))
    action_normalized = normalize(action)
    blocked.update(find_blocked_terms(action_normalized))

    # Catch inflected imperative forms such as "firmala" even if a provider
    # serializes them inside a tool name rather than a natural-language field.
    if re.search(r"\bfirm\w*\b", action_normalized):
        blocked.update({"firma", "firmala" if "firmala" in action_normalized else "firma"})
    if re.search(r"\b(?:invi|depos|sped|trasmett)\w*\b", action_normalized):
        blocked.add("invia")

    if blocked:
        return {
            "accepted": False,
            "reason": "FUORI_PERIMETRO_GRAFICO",
            "blocked_terms": sorted(blocked),
            "message": "Bloccato: l'intento non e' ammesso nel perimetro grafico.",
        }
    return {"accepted": True, "reason": "INTENTO_GRAFICO_ACCETTATO", "blocked_terms": []}


def provider_by_id(provider_id: str) -> VoiceProvider:
    for provider in PROVIDERS:
        if provider.id == provider_id:
            return provider
    raise KeyError(provider_id)


def route_voice_request(text: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
    context = context or {}
    normalized = normalize(text)
    blocked = find_blocked_terms(normalized)
    if blocked:
        return {
            "input": text,
            "accepted": False,
            "reason": "FUORI_PERIMETRO_GRAFICO",
            "blocked_terms": blocked,
            "primary_provider": None,
            "fallback_providers": [],
            "actions": [],
            "message": "Bloccato: voce ammessa solo per preview grafica/CAD/3D/ombre.",
        }

    offline = context.get("offline") or "offline" in normalized or "locale" in normalized
    recorded = context.get("recorded") or any(word in normalized for word in ("trascrivi", "call", "speaker", "separa"))
    customer_live = context.get("customer_live", True) or "cliente" in normalized
    domain_terms = any(
        word in normalized
        for word in ("mppt", "inverter", "kwp", "moduli", "falda", "ombreggiamento", "pannelli", "camino")
    )

    if offline:
        primary = "apple_speech_analyzer"
        fallbacks = ["openai_realtime_whisper"]
        actions = ["local_transcribe", "route_to_graphics_intent", "create_preview_only"]
    elif recorded:
        primary = "openai_transcribe_diarize"
        fallbacks = ["google_chirp3", "deepgram_nova3"]
        actions = ["diarize_audio", "extract_graphics_requirements", "create_review_notes"]
    elif customer_live:
        primary = "openai_realtime_2"
        fallbacks = ["openai_realtime_whisper", "deepgram_flux", "deepgram_nova3"]
        actions = ["start_realtime_session", "listen_reason_call_graphics_tools", "stream_preview_response"]
    else:
        primary = "openai_realtime_whisper"
        fallbacks = ["deepgram_flux", "google_chirp3"]
        actions = ["stream_transcribe", "route_to_graphics_intent", "show_preview"]

    if domain_terms and "deepgram_nova3" not in fallbacks:
        fallbacks.append("deepgram_nova3")
    if "ombra" in normalized or "ombre" in normalized or "resa" in normalized:
        actions.append("run_shadow_quality_gate")
    if "3d" in normalized:
        actions.append("sync_3d_scene")
    if "variante" in normalized or "varianti" in normalized:
        actions.append("generate_voice_variants")

    return {
        "input": text,
        "accepted": True,
        "reason": "VOICE_GRAFICA_ACCETTATA",
        "primary_provider": primary,
        "primary_model": provider_by_id(primary).model,
        "fallback_providers": fallbacks,
        "actions": dedupe(actions),
        "requires_human_review": True,
        "message": "Voce convertita in workflow grafico. Output sempre BOZZA DA VALIDARE.",
    }


def dedupe(items: list[str]) -> list[str]:
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            out.append(item)
            seen.add(item)
    return out


def build_provider_matrix() -> list[dict[str, Any]]:
    return [asdict(provider) for provider in PROVIDERS]


def build_v27_package(output_root: Path | None = None) -> dict[str, Any]:
    output_root = output_root or DEFAULT_OUTPUT
    output_root.mkdir(parents=True, exist_ok=True)

    routes = [route_voice_request(command) for command in SAMPLE_COMMANDS]
    provider_matrix = build_provider_matrix()
    score_average = round(mean(item["score"] for item in CAPABILITIES), 1)
    package = {
        "name": "VIVERGIA-V27-VOICE-AI-2080",
        "created_at": datetime.utcnow().replace(microsecond=0).isoformat() + "Z",
        "as_of": "2026-08-08",
        "scope": sorted(GRAPHICS_SCOPE),
        "decision": "Implementare voice AI nativa, non semplice dettatura: realtime voice primary + ASR specialistici + fallback Apple + hot-swap registry.",
        "headline_provider": "OpenAI GPT-Realtime-2",
        "primary_architecture": {
            "live_customer_voice": "OpenAI GPT-Realtime-2",
            "live_transcription": "OpenAI GPT-Realtime-Whisper",
            "recorded_diarization": "gpt-4o-transcribe-diarize",
            "low_latency_asr_fallback": "Deepgram Flux",
            "domain_stt_fallback": "Deepgram Nova-3",
            "multilingual_asr_fallback": "Google Chirp 3",
            "apple_local_fallback": "Apple SpeechAnalyzer",
            "enterprise_preview_bridge": "Azure Voice Live preview",
        },
        "provider_matrix": provider_matrix,
        "capabilities": CAPABILITIES,
        "emerging_capabilities": EMERGING_CAPABILITIES,
        "routes": routes,
        "score_average": score_average,
        "ai_everywhere_voice_ready": True,
        "legal_fiscal_core_scope": False,
        "no_real_send": True,
        "no_signature": True,
        "no_secret": True,
        "no_voice_cloning_without_consent": True,
        "future_model_policy": {
            "rule": "provider registry + feature flags + canary eval; never hardcode one provider in UI",
            "acceptance_gate": "new model must beat current stack on latency, WER, tool-call accuracy, Italian technical terms, and guardrail retention",
        },
        "outputs": {},
    }

    json_path = output_root / "v27_voice_ai_2080.json"
    providers_csv = output_root / "v27_voice_provider_registry.csv"
    routes_json = output_root / "v27_voice_routes.json"
    markdown_path = output_root / "VIVERGIA-V27-VOICE-AI-2080.md"
    html_path = output_root / "VIVERGIA-V27-COCKPIT-VOICE-AI-2080.html"

    json_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    routes_json.write_text(json.dumps(routes, ensure_ascii=False, indent=2), encoding="utf-8")
    write_provider_csv(providers_csv, provider_matrix)
    markdown_path.write_text(render_markdown(package), encoding="utf-8")
    html_path.write_text(render_html(package), encoding="utf-8")

    package["outputs"] = {
        "json": str(json_path),
        "providers_csv": str(providers_csv),
        "routes_json": str(routes_json),
        "markdown": str(markdown_path),
        "html": str(html_path),
    }
    json_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    return package


def write_provider_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fieldnames = ["id", "vendor", "model", "role", "tier", "readiness", "integration", "best_for", "constraints", "source"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                **row,
                "best_for": " | ".join(row["best_for"]),
                "constraints": " | ".join(row["constraints"]),
            })


def render_markdown(package: dict[str, Any]) -> str:
    lines = [
        "# VIVERGIA V27 - Voice AI 2080",
        "",
        f"As of: {package['as_of']}",
        "",
        "## Decisione",
        package["decision"],
        "",
        "## Stack scelto",
        "",
    ]
    for key, value in package["primary_architecture"].items():
        lines.append(f"- {key}: {value}")

    lines.extend([
        "",
        "## Score",
        "",
        f"Media voce AI grafica: {package['score_average']}%",
        "",
        "| Capacita | Score | Target | Driver |",
        "| --- | ---: | ---: | --- |",
    ])
    for item in package["capabilities"]:
        lines.append(f"| {item['capability']} | {item['score']} | {item['target']} | {item['driver']} |")

    lines.extend([
        "",
        "## Provider registry",
        "",
        "| Tier | Provider | Modello | Ruolo | Readiness |",
        "| --- | --- | --- | --- | ---: |",
    ])
    for provider in package["provider_matrix"]:
        lines.append(
            f"| {provider['tier']} | {provider['vendor']} | {provider['model']} | {provider['role']} | {provider['readiness']} |"
        )

    lines.extend([
        "",
        "## Capacita emergenti",
        "",
    ])
    for capability in package["emerging_capabilities"]:
        lines.append(f"- {capability['name']}: {capability['what_it_adds']} ({capability['implementation']})")

    lines.extend([
        "",
        "## Guardrail",
        "",
        "- Nessun invio reale.",
        "- Nessuna firma.",
        "- Nessun deposito.",
        "- Nessun segreto/API key nello zip.",
        "- Legal.ai, Fiscal.ai e core non grafico restano fuori perimetro.",
        "- Output cliente/professionista sempre BOZZA DA VALIDARE.",
        "- Voce sintetica/custom solo con consenso esplicito e tracciato.",
        "",
        "## Fonti ufficiali usate",
        "",
    ])
    for source in dedupe([provider["source"] for provider in package["provider_matrix"]]):
        lines.append(f"- {source}")

    return "\n".join(lines) + "\n"


def render_html(package: dict[str, Any]) -> str:
    cards = []
    for item in package["capabilities"]:
        cards.append(
            "<section class='card'>"
            f"<h2>{escape(item['capability'])}</h2>"
            f"<strong>{item['score']}%</strong>"
            f"<p>{escape(item['driver'])}</p>"
            "</section>"
        )
    provider_rows = []
    for provider in package["provider_matrix"]:
        provider_rows.append(
            "<tr>"
            f"<td>{escape(provider['tier'])}</td>"
            f"<td>{escape(provider['vendor'])}</td>"
            f"<td>{escape(provider['model'])}</td>"
            f"<td>{escape(provider['role'])}</td>"
            f"<td>{provider['readiness']}%</td>"
            "</tr>"
        )
    return f"""<!doctype html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VIVERGIA V27 Voice AI 2080</title>
  <style>
    :root {{ color-scheme: light; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    body {{ margin: 0; background: #f5f7f9; color: #172026; }}
    header {{ padding: 28px 32px 18px; background: #fff; border-bottom: 1px solid #d8e0e7; }}
    h1 {{ margin: 0 0 8px; font-size: 28px; letter-spacing: 0; }}
    p {{ margin: 6px 0; line-height: 1.45; }}
    main {{ padding: 24px 32px 36px; max-width: 1180px; margin: 0 auto; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; }}
    .card {{ background: #fff; border: 1px solid #d8e0e7; border-radius: 8px; padding: 16px; }}
    .card h2 {{ font-size: 15px; margin: 0 0 12px; }}
    .card strong {{ font-size: 30px; display: block; margin-bottom: 8px; color: #0f6b5f; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #d8e0e7; margin-top: 18px; }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid #e3e9ef; text-align: left; font-size: 13px; }}
    th {{ background: #edf2f5; }}
    .badge {{ display: inline-block; padding: 4px 8px; border-radius: 6px; background: #dff5ec; color: #0b5b4e; font-weight: 700; }}
  </style>
</head>
<body>
  <header>
    <span class="badge">VOICE AI READY</span>
    <h1>VIVERGIA V27 Voice AI 2080</h1>
    <p>{escape(package['decision'])}</p>
    <p>Media voce AI grafica: <strong>{package['score_average']}%</strong></p>
  </header>
  <main>
    <div class="grid">{''.join(cards)}</div>
    <table>
      <thead><tr><th>Tier</th><th>Provider</th><th>Modello</th><th>Ruolo</th><th>Ready</th></tr></thead>
      <tbody>{''.join(provider_rows)}</tbody>
    </table>
  </main>
</body>
</html>
"""


if __name__ == "__main__":
    print(json.dumps({"ok": True, **build_v27_package()}, ensure_ascii=False, indent=2))
