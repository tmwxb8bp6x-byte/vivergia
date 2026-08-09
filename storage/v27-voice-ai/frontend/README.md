# V27 Voice AI · front-end microfono

La pagina integrata e' disponibile su `/portal/voice` dopo il login.

Per provare solo l'interfaccia senza microfono, provider o chiavi aprire:

`/portal/voice?mock=1`

Il browser invia audio esclusivamente a `/portal/voice/ws`; non contiene
`OPENAI_API_KEY` e non parla direttamente con OpenAI. Il consenso viene
registrato server-side prima dell'apertura della sessione.

Output sempre `BOZZA_DA_VALIDARE`. Non sono presenti azioni di firma, invio o
deposito.
