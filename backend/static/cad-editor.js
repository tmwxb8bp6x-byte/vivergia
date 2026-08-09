(() => {
  const root = document.getElementById("cad-editor-app");
  if (!root) return;
  const intent = document.getElementById("cad-intent"), propose = document.getElementById("cad-propose");
  const confirm = document.getElementById("cad-confirm"), undo = document.getElementById("cad-undo"), redo = document.getElementById("cad-redo");
  const diff = document.getElementById("cad-diff"), error = document.getElementById("cad-error"), audit = document.getElementById("cad-audit");
  const sceneFrame = document.getElementById("cad-3d-view");
  let patchId = null;
  const reloadScene = () => { if (sceneFrame) sceneFrame.src = `${sceneFrame.src.split("?")[0]}?refresh=${Date.now()}`; };
  const call = async (path, body = {}) => { const response = await fetch(`/portal/cad-editor/${path}`, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); const data = await response.json(); if (!response.ok) throw new Error(data.detail || "Operazione non disponibile"); return data; };
  const show = (data) => { patchId = data.patch_id; diff.textContent = JSON.stringify({stato: data.stato, diff: data.diff, prima: data.before, dopo: data.after, label: data.label}, null, 2); confirm.disabled = false; undo.disabled = true; redo.disabled = true; };
  propose.onclick = async () => { error.textContent = ""; try { show(await call("propose", {intent: {action: "move_module", module_id: "POD-M1", delta: {x: 0.4}}, source: "editor_testo"})); } catch (e) { error.textContent = e.message; } };
  confirm.onclick = async () => { try { const data = await call("apply", {patch_id: patchId}); diff.textContent = JSON.stringify(data, null, 2); confirm.disabled = true; undo.disabled = false; redo.disabled = true; reloadScene(); } catch (e) { error.textContent = e.message; } };
  undo.onclick = async () => { const data = await call("undo"); diff.textContent = JSON.stringify(data, null, 2); undo.disabled = true; redo.disabled = false; reloadScene(); };
  redo.onclick = async () => { const data = await call("redo"); diff.textContent = JSON.stringify(data, null, 2); undo.disabled = false; redo.disabled = true; reloadScene(); };
})();
