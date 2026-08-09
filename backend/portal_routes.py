"""Thin-client portal routes for the first Dogane slice."""
from __future__ import annotations

import hashlib
import hmac
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from . import models
from .abbonamenti import current_subscription, require_active_subscription, subscription_payload
from .audit import audit_event
from .config import BASE_DIR, PORTAL_LINK_SECRET
from .db import get_session
from .security import create_session_token, token_digest, user_from_bearer, verify_password
from .storage import storage
from .auth_providers import available_identity_providers
from .webauthn_auth import (
    authentication_options,
    registration_options,
    verify_authentication,
    verify_registration,
)
from .portal_verticals import VERTICALS, build_vertical_result
from .copilot import AI_LABEL, StubCopilotProvider, extract_document_bytes, parse_unified_intake
from .v27_voice_realtime import OpenAIRealtimeAdapter
from .cad_editor import CadEditorSession
from .cad_scene_assets import resolve_podenzano_glb, resolve_pontecorvo_glb, resolve_via_bidone_gltf


router = APIRouter(prefix="/portal")
templates = Jinja2Templates(directory=str(BASE_DIR / "backend" / "templates"))
_CAD_EDITOR_SESSIONS: dict[int, CadEditorSession] = {}


def _cad_editor_session(user: models.Utente) -> CadEditorSession:
    return _CAD_EDITOR_SESSIONS.setdefault(user.id, CadEditorSession())


def _record_cad_audit(session: Session, user: models.Utente, editor: CadEditorSession) -> None:
    for record in editor.new_audit_records():
        audit_event(session, "CadPatch", user.id, record["azione"], user.id, record)
    session.commit()


def _session_user(request: Request, session: Session) -> models.Utente:
    raw = request.cookies.get("vivergia_session")
    authorization = request.headers.get("Authorization")
    user = user_from_bearer(session, f"Bearer {raw}" if raw else authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Sessione portale richiesta.")
    return user


def _page_context(request: Request, user: models.Utente, **extra: Any) -> dict[str, Any]:
    return {
        "request": request,
        "user": user,
        "subscription": None,
        "watermark": "BOZZA DA VALIDARE",
        "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana",
        **extra,
    }


def _signature(declaration_id: int) -> str:
    return hmac.new(PORTAL_LINK_SECRET.encode(), str(declaration_id).encode(), hashlib.sha256).hexdigest()[:24]


def _signed_id(value: str) -> int:
    try:
        raw_id, signature = value.split(".", 1)
        declaration_id = int(raw_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=404, detail="Link non valido.")
    if not hmac.compare_digest(signature, _signature(declaration_id)):
        raise HTTPException(status_code=404, detail="Link non valido.")
    return declaration_id


@router.get("/login", response_class=HTMLResponse, include_in_schema=False)
def portal_login(request: Request):
    return templates.TemplateResponse(request, "login.html", {"request": request, "watermark": "BOZZA DA VALIDARE"})


@router.post("/login", response_class=HTMLResponse, include_in_schema=False)
def portal_login_submit(request: Request, email: str = Form(...), password: str = Form(...), session: Session = Depends(get_session)):
    user = session.query(models.Utente).filter(models.Utente.email == email.strip().lower()).first()
    if not user or not user.hash_pw or not verify_password(password, user.hash_pw):
        return templates.TemplateResponse(request, "login.html", {"request": request, "error": "Credenziali non valide.", "watermark": "BOZZA DA VALIDARE"}, status_code=401)
    raw, _ = create_session_token(session, user)
    session.commit()
    response = RedirectResponse("/portal", status_code=303)
    response.set_cookie("vivergia_session", raw, httponly=True, secure=False, samesite="lax", max_age=43200)
    return response


@router.get("/auth/providers")
def identity_providers():
    return {"providers": available_identity_providers(), "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana"}


@router.post("/auth/passkey/register/options")
def passkey_register_options(request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    challenge_id, options = registration_options(session, user)
    session.commit()
    return {"challenge_id": challenge_id, "options": options, "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana"}


@router.post("/auth/passkey/register/verify")
def passkey_register_verify(
    request: Request,
    payload: dict[str, Any] = Body(...),
    session: Session = Depends(get_session),
):
    user = _session_user(request, session)
    try:
        credential = verify_registration(session, user, str(payload["challenge_id"]), payload["credential"])
    except Exception as exc:
        session.rollback()
        raise HTTPException(status_code=400, detail=f"Registrazione passkey non valida: {exc}") from exc
    audit_event(session, "Utente", user.id, "REGISTRA_PASSKEY", user.id, {"credential_id": credential.credential_id})
    session.commit()
    return {"ok": True, "provider": "webauthn_fido2", "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana"}


@router.post("/auth/passkey/login/options")
def passkey_login_options(email: str | None = Form(None), session: Session = Depends(get_session)):
    challenge_id, options = authentication_options(session, email)
    session.commit()
    return {"challenge_id": challenge_id, "options": options}


@router.post("/auth/passkey/login/verify")
def passkey_login_verify(payload: dict[str, Any] = Body(...), session: Session = Depends(get_session)):
    try:
        user = verify_authentication(session, str(payload["challenge_id"]), payload["credential"])
    except Exception as exc:
        session.rollback()
        raise HTTPException(status_code=401, detail=f"Autenticazione passkey non valida: {exc}") from exc
    raw, token = create_session_token(session, user)
    audit_event(session, "Utente", user.id, "LOGIN_PASSKEY", user.id, {"provider": "webauthn_fido2"})
    session.commit()
    response = JSONResponse({"ok": True, "user": {"id": user.id, "email": user.email, "ruolo": user.ruolo}, "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana"})
    response.set_cookie("vivergia_session", raw, httponly=True, secure=False, samesite="lax", max_age=43200)
    return response


@router.get("/logout", include_in_schema=False)
def portal_logout(request: Request, session: Session = Depends(get_session)):
    raw = request.cookies.get("vivergia_session")
    if raw:
        token = session.query(models.SessionToken).filter(models.SessionToken.token_hash == token_digest(raw)).first()
        if token:
            token.revoked_at = datetime.utcnow()
            session.commit()
    response = RedirectResponse("/portal/login", status_code=303)
    response.delete_cookie("vivergia_session")
    return response


@router.get("", response_class=HTMLResponse, include_in_schema=False)
def portal_home(request: Request, session: Session = Depends(get_session)):
    try:
        user = _session_user(request, session)
    except HTTPException:
        return RedirectResponse("/portal/login", status_code=303)
    subscription = current_subscription(session, user.id)
    declarations = []
    if user.ruolo == "cliente" and user.titolare_id:
        declarations = session.query(models.Dichiarazione).filter(models.Dichiarazione.titolare_id == user.titolare_id).order_by(models.Dichiarazione.id.desc()).limit(12).all()
    elif user.ruolo == "operatore":
        declarations = session.query(models.Dichiarazione).order_by(models.Dichiarazione.id.desc()).limit(12).all()
    return templates.TemplateResponse(request, "dashboard.html", _page_context(request, user, subscription=subscription_payload(subscription), declarations=declarations, verticals=VERTICALS))


@router.get("/voice", response_class=HTMLResponse, include_in_schema=False)
def portal_voice(request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    return templates.TemplateResponse(request, "voice.html", _page_context(request, user, vertical_key="voice"))


@router.get("/cad-editor", response_class=HTMLResponse, include_in_schema=False)
def cad_editor_page(request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    editor = _cad_editor_session(user)
    return templates.TemplateResponse(request, "cad_editor.html", _page_context(request, user, vertical_key="cad-editor", asset=editor.asset, assets=editor.assets, capabilities=editor.capability_summary()))


@router.post("/cad-editor/propose")
def cad_editor_propose(payload: dict[str, Any] = Body(...), request: Request = None, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    editor = _cad_editor_session(user)
    intent = payload.get("intent") or {}
    if not isinstance(intent, dict):
        raise HTTPException(status_code=422, detail="Intent strutturato richiesto.")
    try:
        result = editor.propose(intent, source=str(payload.get("source") or "editor"))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _record_cad_audit(session, user, editor)
    return {**result, "asset": editor.asset, "scene_status": editor.scene.get("status")}


@router.post("/cad-editor/proactive")
def cad_editor_proactive(request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    editor = _cad_editor_session(user)
    result = editor.proactive_proposals()
    _record_cad_audit(session, user, editor)
    return {"proposte": result, "capabilities": editor.capability_summary(), "stato_output": "BOZZA_DA_VALIDARE"}


@router.get("/cad-editor/scene", response_class=HTMLResponse, include_in_schema=False)
def cad_editor_scene(request: Request, site: str = "podenzano", session: Session = Depends(get_session)):
    user = _session_user(request, session)
    return HTMLResponse(_cad_editor_session(user).scene_html(site))


@router.get("/cad-editor/assets/{site}.glb", include_in_schema=False)
def cad_editor_asset(site: str, request: Request, session: Session = Depends(get_session)):
    _session_user(request, session)
    resolver = {"podenzano": resolve_podenzano_glb, "pontecorvo": resolve_pontecorvo_glb}.get(site.lower())
    if resolver is None:
        raise HTTPException(status_code=404, detail="Asset 3D non censito.")
    asset = resolver()
    if asset["stato"] != "REALE_DISPONIBILE":
        raise HTTPException(status_code=404, detail={"stato": asset["stato"], "source": asset["source"]})
    return FileResponse(asset["path"], media_type="model/gltf-binary", filename=asset["filename"])


@router.get("/cad-editor/assets/{site}.gltf", include_in_schema=False)
def cad_editor_gltf_asset(site: str, request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    resolver = {"via-bidone": resolve_via_bidone_gltf}.get(site.lower())
    if resolver is None:
        raise HTTPException(status_code=404, detail="Asset GLTF non censito.")
    asset = resolver()
    if asset["stato"] != "REALE_DISPONIBILE":
        raise HTTPException(status_code=404, detail={"stato": asset["stato"], "source": asset["source"]})
    return FileResponse(asset["path"], media_type="model/gltf+json", filename=asset["filename"])


@router.post("/cad-editor/apply")
def cad_editor_apply(payload: dict[str, Any] = Body(...), request: Request = None, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    editor = _cad_editor_session(user)
    patch_id = str(payload.get("patch_id") or "")
    confirmation_token = str(payload.get("confirmation_token") or "")
    if not confirmation_token:
        raise HTTPException(status_code=422, detail="Token di conferma della preview obbligatorio.")
    try:
        result = editor.confirm_apply(patch_id, actor=f"utente-{user.id}", confirmation_token=confirmation_token)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _record_cad_audit(session, user, editor)
    return {**result, "asset": editor.asset}


@router.post("/cad-editor/undo")
def cad_editor_undo(request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    editor = _cad_editor_session(user)
    try:
        result = editor.undo()
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _record_cad_audit(session, user, editor)
    return result


@router.post("/cad-editor/redo")
def cad_editor_redo(request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    editor = _cad_editor_session(user)
    try:
        result = editor.redo()
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _record_cad_audit(session, user, editor)
    return result


@router.post("/voice/consent")
def portal_voice_consent(request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    event = audit_event(
        session, "voice_ai", user.id, "CONSENSO_MICROFONO_ELABORAZIONE_AI", user.id,
        {"consenso": True, "versione": "voice-ai-consent-v1", "scopo": "microfono e trasformazione voce in preview grafica", "stato_output": "BOZZA_DA_VALIDARE"},
    )
    session.commit()
    return {"ok": True, "audit_id": event.id, "versione": "voice-ai-consent-v1"}


@router.websocket("/voice/ws")
async def portal_voice_socket(websocket: WebSocket, session: Session = Depends(get_session)):
    raw = websocket.cookies.get("vivergia_session")
    try:
        user = user_from_bearer(session, f"Bearer {raw}" if raw else websocket.headers.get("Authorization"))
    except HTTPException:
        user = None
    if not user:
        await websocket.close(code=1008, reason="Sessione portale richiesta")
        return
    await websocket.accept()
    audio = bytearray()
    consent_audit_id = None
    adapter = OpenAIRealtimeAdapter()
    try:
        while True:
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                break
            if message.get("bytes") is not None:
                audio.extend(message["bytes"])
                await websocket.send_json({"type": "listening", "stato": "IN_ASCOLTO"})
                continue
            if not message.get("text"):
                continue
            payload = json.loads(message["text"])
            if payload.get("type") == "start":
                consent_audit_id = int(payload.get("consent_audit_id") or 0) or None
                valid = bool(consent_audit_id and session.query(models.AuditEvent).filter(
                    models.AuditEvent.id == consent_audit_id,
                    models.AuditEvent.entita == "voice_ai",
                    models.AuditEvent.entita_id == user.id,
                    models.AuditEvent.attore_utente_id == user.id,
                    models.AuditEvent.azione == "CONSENSO_MICROFONO_ELABORAZIONE_AI",
                ).first())
                if not valid:
                    await websocket.send_json({"type": "error", "message": "Consenso microfono/AI mancante."})
                    continue
                await websocket.send_json({"type": "ready", "stato": "IN_ASCOLTO", "ai_disclosure": "Stai interagendo con un sistema di intelligenza artificiale. Le azioni vocali modificano solo una preview grafica e richiedono validazione umana."})
            elif payload.get("type") == "stop":
                if not consent_audit_id:
                    await websocket.send_json({"type": "error", "message": "Consenso microfono/AI mancante."})
                    continue
                result = await run_in_threadpool(adapter.process, bytes(audio), context={"user_id": user.id, "voice_consent_audit_id": consent_audit_id})
                if result.get("accepted") and result.get("intent"):
                    editor = _cad_editor_session(user)
                    try:
                        result["editor_preview"] = editor.propose(result["intent"], source="V27_voice")
                        _record_cad_audit(session, user, editor)
                    except Exception as exc:
                        result["editor_preview_error"] = str(exc)
                await websocket.send_json({"type": "result", **result})
                audio.clear()
    except (WebSocketDisconnect, json.JSONDecodeError):
        pass
    finally:
        session.close()


@router.get("/dogane", response_class=HTMLResponse, include_in_schema=False)
def dogane_form(request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    require_active_subscription(session, user) if user.ruolo == "operatore" else None
    return templates.TemplateResponse(request, "dogane.html", _page_context(request, user, mode="form", result=None))


@router.post("/dogane", response_class=HTMLResponse, include_in_schema=False)
def dogane_create(
    request: Request,
    denominazione: str = Form(...),
    email: str = Form(...),
    sede: str = Form(...),
    pod: str = Form(...),
    ubicazione: str = Form(...),
    potenza_kw: float = Form(...),
    anno_imposta: int = Form(2025),
    periodo: str = Form("ANNO"),
    prodotta_kwh_mese: float = Form(1000.0),
    immessa_kwh_mese: float = Form(500.0),
    regime_fiscale: str = Form("assoggettato"),
    licenza_adm: str = Form(""),
    diritto_licenza_eur: str = Form(""),
    session: Session = Depends(get_session),
):
    user = _session_user(request, session)
    if user.ruolo != "operatore":
        raise HTTPException(status_code=403, detail="Solo lo Studio può preparare una nuova dichiarazione.")
    require_active_subscription(session, user)
    from . import app as api

    mesi = api.period_months(periodo)
    titolare = models.Titolare(
        denominazione=denominazione.strip(), cf_piva="DA_COMPLETARE", codice_ditta_adm="TOE90000C",
        sede=sede.strip(), referente=None, email=email.strip(), ufficio_adm="DA_COMPLETARE",
    )
    impianto = models.Impianto(
        titolare=titolare, pod=pod.strip(), potenza_kw=potenza_kw, tipo="FV",
        ubicazione=ubicazione.strip(), data_attivazione="01/01/2025", officina_elettrica=potenza_kw > 20,
        regime="autoconsumo+cessione", regime_fiscale=regime_fiscale,
    )
    record = models.Dichiarazione(
        titolare=titolare, impianto=impianto, anno_imposta=anno_imposta, periodo=periodo,
        acconti_versati_eur=0.0, stato="BOZZA", canale_invio="spid_cliente", regime_fiscale=regime_fiscale,
    )
    for mese in mesi:
        record.letture.append(models.LetturaMese(mese=mese, prodotta_kwh=prodotta_kwh_mese, immessa_kwh=immessa_kwh_mese))
    session.add(record)
    session.flush()
    errors = api.validation_errors(record)
    if errors:
        record.stato = "BLOCCATA"
        for message in errors:
            record.blocchi.append(models.ValidazioneBloccante(tipo="INTAKE", messaggio=message, risolta=False))
        audit_event(session, "Dichiarazione", record.id, "BLOCCA_INTAKE_PORTALE", user.id, {"errori": errors})
        session.commit()
        return templates.TemplateResponse(request, "dogane.html", _page_context(request, user, mode="form", error="Dati incompleti o incoerenti: " + " ".join(errors), result=record))
    try:
        snapshot, pdf_ref, xml_ref = api.run_calculation(
            record,
            licenza_adm=licenza_adm.strip() or None,
            diritto_licenza_eur=diritto_licenza_eur.strip() or None,
        )
        record.risultato_snapshot = __import__("json").dumps(snapshot, ensure_ascii=False, default=str)
        record.pdf_ref, record.xml_ref = pdf_ref, xml_ref
        api.state_change(session, record, "CALCOLATA", user, "CALCOLO_PORTALE_DOGANE", {"xml": snapshot.get("xml_status")})
        api.state_change(session, record, "IN_REVISIONE_CLIENTE", user, "INVIO_REVISIONE_PORTALE_DOGANE")
        session.commit()
    except Exception as exc:
        session.rollback()
        return templates.TemplateResponse(request, "dogane.html", _page_context(request, user, mode="form", error=f"Calcolo non completato: {type(exc).__name__}: {exc}", result=None), status_code=422)
    return RedirectResponse(f"/portal/dogane/{record.id}", status_code=303)


@router.get("/dogane/{declaration_id}", response_class=HTMLResponse, include_in_schema=False)
def dogane_detail(declaration_id: int, request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    record = session.get(models.Dichiarazione, declaration_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dichiarazione non trovata.")
    if user.ruolo == "cliente" and user.titolare_id != record.titolare_id:
        raise HTTPException(status_code=403, detail="Accesso non autorizzato.")
    snapshot = __import__("json").loads(record.risultato_snapshot) if record.risultato_snapshot else {}
    status_link = f"/portal/status/{record.id}.{_signature(record.id)}"
    return templates.TemplateResponse(request, "dogane.html", _page_context(request, user, mode="result", record=record, snapshot=snapshot, status_link=status_link))


@router.get("/motori", include_in_schema=False)
def portal_motori_gate(request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    require_active_subscription(session, user)
    return {"ok": True, "motori": list(VERTICALS), "stato": "ACCESSO_AUTORIZZATO"}


@router.get("/dossier", include_in_schema=False)
def portal_dossier_gate(request: Request, session: Session = Depends(get_session)):
    user = _session_user(request, session)
    require_active_subscription(session, user)
    return {"ok": True, "stato": "BOZZA_DA_VALIDARE", "motori": list(VERTICALS), "cartiglio": "BOZZA DA VALIDARE"}


@router.get("/{vertical}", response_class=HTMLResponse, include_in_schema=False)
def vertical_form(vertical: str, request: Request, session: Session = Depends(get_session)):
    if vertical not in VERTICALS:
        raise HTTPException(status_code=404, detail="Motore non trovato.")
    user = _session_user(request, session)
    if user.ruolo == "operatore":
        require_active_subscription(session, user)
    return templates.TemplateResponse(request, "vertical.html", _page_context(request, user, vertical=VERTICALS[vertical], vertical_key=vertical, mode="form", result=None))


@router.get("/status/{signed_id}", response_class=HTMLResponse, include_in_schema=False)
def public_status(signed_id: str, request: Request, session: Session = Depends(get_session)):
    declaration_id = _signed_id(signed_id)
    record = session.get(models.Dichiarazione, declaration_id)
    if not record:
        raise HTTPException(status_code=404, detail="Pratica non trovata.")
    return templates.TemplateResponse(request, "status.html", {"request": request, "record": record, "watermark": "BOZZA DA VALIDARE"})


@router.post("/intake/parse")
def parse_natural_intake(text: str = Form(...), session: Session = Depends(get_session)):
    # Parsing volutamente limitato: precompila, non sostituisce la revisione umana.
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*kW", text, flags=re.I)
    address = re.sub(r"\b\d+(?:[.,]\d+)?\s*kW\b", "", text, flags=re.I)
    address = re.sub(r"^(?:carica|crea|prepara)\s+(?:un|una)\s*", "", address, flags=re.I).strip(" ,")
    return {"potenza_kw": float(match.group(1).replace(",", ".")) if match else None, "ubicazione": address or None, "stato": "PRECOMPILAZIONE_DA_VERIFICARE"}


@router.post("/copilot")
def copilot(request: Request, message: str = Form(...), vertical: str = Form("dashboard"), context_json: str | None = Form(None), session: Session = Depends(get_session)):
    user = _session_user(request, session)
    try:
        context = json.loads(context_json) if context_json else {}
    except json.JSONDecodeError:
        context = {}
    result = StubCopilotProvider().answer(message, vertical=vertical, context=context)
    audit_event(session, "CopilotInteraction", user.id, "COPILOT_RICHIESTA", user.id, {"vertical": vertical, "message": message[:500], "stato": result["stato"], "citazioni": result["citations"]})
    session.commit()
    return result


@router.post("/intake/parse-unified")
def parse_unified_intake_route(request: Request, text: str = Form(...), session: Session = Depends(get_session)):
    user = _session_user(request, session)
    result = parse_unified_intake(text)
    audit_event(session, "CopilotInteraction", user.id, "INTAKE_NATURALE", user.id, {"input": text[:500], "output": result})
    session.commit()
    return {**result, "ai_label": AI_LABEL}


@router.post("/documents/extract")
async def extract_document(request: Request, file: UploadFile = File(...), session: Session = Depends(get_session)):
    user = _session_user(request, session)
    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File oltre il limite di 15 MB.")
    result = extract_document_bytes(file.filename or "upload.bin", content)
    audit_event(session, "CopilotInteraction", user.id, "UPLOAD_E_LEGGI", user.id, {"filename": result["filename"], "bytes": result["bytes"], "stato": result["stato"], "campi": result["campi"]})
    session.commit()
    return result


@router.post("/uploads")
def portal_upload(request: Request, file: UploadFile = File(...), declaration_id: int | None = Form(None), session: Session = Depends(get_session)):
    user = _session_user(request, session)
    if declaration_id is None:
        raise HTTPException(status_code=422, detail="Indicare la pratica associata.")
    record = session.get(models.Dichiarazione, declaration_id)
    if not record or (user.ruolo == "cliente" and user.titolare_id != record.titolare_id):
        raise HTTPException(status_code=404, detail="Pratica non trovata.")
    safe_name = Path(file.filename or "upload.bin").name
    ref = storage.save_upload(record.id, safe_name, file.file)
    audit_event(session, "Dichiarazione", record.id, "UPLOAD_PORTALE", user.id, {"ref": ref, "filename": safe_name})
    session.commit()
    return {"ok": True, "ref": ref, "stato": "RICEVUTO_DA_VALIDARE"}


@router.post("/{vertical}", response_class=HTMLResponse, include_in_schema=False)
async def vertical_run(vertical: str, request: Request, session: Session = Depends(get_session)):
    if vertical not in VERTICALS:
        raise HTTPException(status_code=404, detail="Motore non trovato.")
    user = _session_user(request, session)
    if user.ruolo != "operatore":
        raise HTTPException(status_code=403, detail="Solo lo Studio può avviare un motore.")
    require_active_subscription(session, user)
    form = await request.form()
    payload = {key: value for key, value in form.items()}
    result = build_vertical_result(vertical, payload)
    return templates.TemplateResponse(request, "vertical.html", _page_context(request, user, vertical=VERTICALS[vertical], vertical_key=vertical, mode="result", result=result))
