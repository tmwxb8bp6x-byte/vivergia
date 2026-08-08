(() => {
  const root = document.getElementById("voice-app");
  if (!root) return;
  const consent = document.getElementById("voice-consent");
  const toggle = document.getElementById("voice-toggle");
  const status = document.getElementById("voice-status");
  const error = document.getElementById("voice-error");
  const transcript = document.getElementById("voice-transcript");
  const result = document.getElementById("voice-result");
  const disclosure = document.getElementById("ai-disclosure");
  const mock = new URLSearchParams(location.search).get("mock") === "1";
  let socket = null, audioContext = null, source = null, processor = null;
  let consentAuditId = null, listening = false;

  const setError = (message) => { error.textContent = message || ""; };
  const setStatus = (label, state) => { status.dataset.state = state; status.querySelector("b").textContent = label; };

  consent.addEventListener("change", async () => {
    toggle.disabled = !consent.checked;
    if (!consent.checked) { consentAuditId = null; return; }
    disclosure.hidden = false;
    if (mock) { consentAuditId = "mock-consent"; return; }
    try {
      const response = await fetch("/portal/voice/consent", {method: "POST", headers: {"Accept": "application/json"}});
      if (!response.ok) throw new Error("Consenso non registrato dal server.");
      consentAuditId = (await response.json()).audit_id;
    } catch (err) {
      consent.checked = false; toggle.disabled = true; setError(err.message); setStatus("Consenso non registrato", "error");
    }
  });

  function pcm16(input) {
    const output = new ArrayBuffer(input.length * 2), view = new DataView(output);
    input.forEach((value, index) => view.setInt16(index * 2, Math.max(-1, Math.min(1, value)) * 0x7fff, true));
    return output;
  }

  async function startAudio() {
    const stream = await navigator.mediaDevices.getUserMedia({audio: {channelCount: 1}});
    audioContext = new (window.AudioContext || window.webkitAudioContext)({sampleRate: 24000});
    source = audioContext.createMediaStreamSource(stream);
    processor = audioContext.createScriptProcessor(4096, 1, 1);
    processor.onaudioprocess = (event) => {
      if (listening && socket && socket.readyState === WebSocket.OPEN) socket.send(pcm16(event.inputBuffer.getChannelData(0)));
    };
    source.connect(processor); processor.connect(audioContext.destination);
    return stream;
  }

  async function stopAudio(stream) {
    listening = false;
    if (processor) processor.disconnect(); if (source) source.disconnect();
    if (audioContext) await audioContext.close();
    if (stream) stream.getTracks().forEach((track) => track.stop());
  }

  async function start() {
    setError(""); setStatus("Connessione al server...", "connecting"); toggle.disabled = true;
    if (mock) { listening = true; setStatus("In ascolto · mock", "listening"); toggle.textContent = "Ferma ascolto"; toggle.disabled = false; return; }
    if (!navigator.mediaDevices?.getUserMedia) throw new Error("Questo browser non espone il microfono. Usa HTTPS o localhost.");
    const protocol = location.protocol === "https:" ? "wss" : "ws";
    socket = new WebSocket(`${protocol}://${location.host}${root.dataset.websocketPath}`);
    socket.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      if (payload.type === "ready" || payload.type === "listening") { setStatus("In ascolto", "listening"); disclosure.textContent = payload.ai_disclosure || disclosure.textContent; }
      if (payload.type === "result") showResult(payload);
      if (payload.type === "error") { setError(payload.message); setStatus("Errore sessione", "error"); }
    };
    await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = () => reject(new Error("Connessione al server voice non disponibile.")); });
    socket.send(JSON.stringify({type: "start", consent_audit_id: consentAuditId}));
    root._stream = await startAudio(); listening = true; setStatus("In ascolto", "listening"); toggle.textContent = "Ferma ascolto"; toggle.disabled = false;
  }

  async function stop() {
    toggle.disabled = true;
    if (mock) {
      showResult({transcript: "Evidenzia la falda sud", preview: {patch: {operation: "highlight_roof_plane", target: "sud"}}, stato_output: "BOZZA_DA_VALIDARE", preview_only: true});
      listening = false; setStatus("Preview pronta", "done"); toggle.textContent = "Avvia ascolto"; toggle.disabled = false; return;
    }
    await stopAudio(root._stream);
    if (socket?.readyState === WebSocket.OPEN) { socket.send(JSON.stringify({type: "stop"})); setStatus("Elaborazione server...", "processing"); }
    toggle.textContent = "Avvia ascolto"; toggle.disabled = false;
  }

  function showResult(payload) {
    transcript.textContent = payload.transcript || "Trascrizione non disponibile.";
    const blocked = payload.accepted === false;
    result.textContent = blocked ? "Bloccato: solo preview grafica." : `Preview: ${payload.preview?.patch?.operation || "azione grafica"} · BOZZA DA VALIDARE`;
    result.dataset.state = blocked ? "blocked" : "ok";
    setStatus(blocked ? "Comando bloccato" : "Preview pronta", blocked ? "blocked" : "done");
  }

  toggle.addEventListener("click", async () => {
    try { if (listening) await stop(); else await start(); }
    catch (err) { setError(err.message || "Microfono non disponibile."); setStatus("Microfono non attivo", "error"); toggle.textContent = "Avvia ascolto"; toggle.disabled = !consent.checked; }
  });
})();
