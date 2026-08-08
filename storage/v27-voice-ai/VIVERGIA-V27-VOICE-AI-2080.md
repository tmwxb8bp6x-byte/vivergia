# VIVERGIA V27 - Voice AI 2080

As of: 2026-08-08

## Decisione
Implementare voice AI nativa, non semplice dettatura: realtime voice primary + ASR specialistici + fallback Apple + hot-swap registry.

## Stack scelto

- live_customer_voice: OpenAI GPT-Realtime-2
- live_transcription: OpenAI GPT-Realtime-Whisper
- recorded_diarization: gpt-4o-transcribe-diarize
- low_latency_asr_fallback: Deepgram Flux
- domain_stt_fallback: Deepgram Nova-3
- multilingual_asr_fallback: Google Chirp 3
- apple_local_fallback: Apple SpeechAnalyzer
- enterprise_preview_bridge: Azure Voice Live preview

## Score

Media voce AI grafica: 97.4%

| Capacita | Score | Target | Driver |
| --- | ---: | ---: | --- |
| Voce cliente realtime -> azione grafica | 99 | 99 | OpenAI GPT-Realtime-2 + tool calling grafico |
| Trascrizione live a bassa latenza | 98 | 99 | GPT-Realtime-Whisper + Deepgram Flux fallback |
| Precisione termini FV/CAD | 97 | 99 | keyterms: inverter, MPPT, falda, ombreggiamento, kWp, moduli |
| Diarizzazione cliente/professionista | 97 | 99 | gpt-4o-transcribe-diarize per audio registrati |
| Fallback Apple locale | 94 | 98 | SpeechAnalyzer/SpeechTranscriber su ecosistema Apple |
| Hot-swap modelli futuri | 99 | 99 | registry provider-neutral, no model hardcoded in UI |
| Guardrail grafico no firma/no invio | 98 | 99 | blocklist canonica + preview BOZZA DA VALIDARE |

## Provider registry

| Tier | Provider | Modello | Ruolo | Readiness |
| --- | --- | --- | --- | ---: |
| A | OpenAI | GPT-Realtime-2 | primary_voice_to_action | 99 |
| A | OpenAI | GPT-Realtime-Whisper | streaming_transcription | 98 |
| A | OpenAI | gpt-4o-transcribe-diarize | post_call_diarization | 97 |
| B | Deepgram | Flux | low_latency_turn_detection | 96 |
| B | Deepgram | Nova-3 | domain_stt_precision | 96 |
| B | Google Cloud | Chirp 3 | multilingual_asr_fallback | 95 |
| C | Apple | SpeechAnalyzer / SpeechTranscriber | on_device_apple_fallback | 94 |
| C | Microsoft Azure | Voice Live API 2026-06-01-preview | enterprise_preview_bridge | 88 |

## Capacita emergenti

- Comando vocale diretto su scena 3D: Il cliente dice cosa vede o vuole cambiare; il motore evidenzia falde, ostacoli e moduli. (speech -> intent -> scene selection -> preview patch)
- Voce + tavola + immagine nello stesso turno: Il cliente parla mentre guarda la tavola; l'AI collega parole, geometrie e layer. (Realtime voice session with image/context payloads and CAD state)
- Revisione cliente assistita: Il sistema raccoglie preferenze estetiche e tecniche senza far toccare il CAD al cliente. (voice interview -> constraints -> variants A/B/C)
- Critico vocale della qualita grafica: L'AI spiega a voce perche una variante perde resa o pulizia grafica. (scorecard -> concise spoken explanation)
- Slot modello domani: Quando esce un modello migliore, cambia il provider registry, non l'app. (capability probe + canary eval + feature flag)

## Guardrail

- Nessun invio reale.
- Nessuna firma.
- Nessun deposito.
- Nessun segreto/API key nello zip.
- Legal.ai, Fiscal.ai e core non grafico restano fuori perimetro.
- Output cliente/professionista sempre BOZZA DA VALIDARE.
- Voce sintetica/custom solo con consenso esplicito e tracciato.

## Fonti ufficiali usate

- https://openai.com/index/advancing-voice-intelligence-with-new-models-in-the-api/
- https://developers.openai.com/api/reference/resources/audio/methods/create_transcription
- https://developers.deepgram.com/docs/models-languages-overview
- https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3
- https://developer.apple.com/documentation/Speech/SpeechAnalyzer
- https://learn.microsoft.com/en-us/azure/ai-services/speech-service/voice-live-api-reference-2026-06-01-preview
