import json
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from . import models, schemas
from .abbonamenti import (
    STATO_IN_ATTESA,
    current_subscription,
    fixed_price,
    payment_provider,
    plan,
    plans_config,
    require_active_subscription,
    subscription_payload,
)
from .commesse import commessa_payload, create_commessa, parse_import
from .adapters.indogana import DichiarazioneMeta, adapter_for_channel
from .audit import audit_event
from .market_overlap import build_overlap_report
from .config import BASE_DIR, CANALE_INVIO_DEFAULT, DEV_HOST, DEV_PORT, MOTORE_DOGANE_DIR, PORTAL_ORIGINS, SEED_MODE
from .db import get_session, init_db
from .motore_bridge import run_calculation, validation_errors
from .pratiche import persist_pratiche, pratiche_payload
from .preventivi import payload as preventivo_payload, persist_preventivo
from .relazioni_tecniche import payload as relazione_payload, persist_relazione
from .calcoli_esecutivi import payload as calcolo_payload, persist_calcoli
from .security import create_session_token, get_current_user, hash_password, require_role, token_digest, user_from_bearer, verify_password
from .seed import seed_initial_data
from .state_machine import (
    BLOCCATA,
    BOZZA,
    CALCOLATA,
    CONFERMATA,
    IN_REVISIONE_CLIENTE,
    INVIATA,
    RICEVUTA_OK,
    RICEVUTA_SCARTO,
    STATI_CALCOLABILI,
    STATI_MODIFICABILI,
    TransizioneStatoNonValida,
    verifica_transizione,
)
from .storage import storage
from .portal_app import via_bidone_case as build_unified_portal_case
from .portal_routes import router as portal_router

import sys

if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))

from parametri_fiscali import (  # noqa: E402
    ALIQUOTA_ACCISA_EUR_MWH,
    DIRITTO_LICENZA_ANNUO_EUR,
    DIRITTO_LICENZA_STATO,
    ESENZIONE_AUTOCONSUMO_KWH,
    FONTE_SCADENZE_DICHIARAZIONE,
    NOTA_PARAMETRI_FISCALI,
    PARAMETRI_FISCALI_PLACEHOLDER,
    PRIMO_ANNO_REGIME_SEMESTRALE,
    REGIME_FISCALE_ASSOGGETTATO,
    REGIME_FISCALE_DEFAULT_FV,
    REGIMI_FISCALI,
    ULTIMO_ANNO_REGIME_ANNUALE,
    periodo_previsto_da_regime,
    scadenza_dichiarazione,
    scadenza_dichiarazione_label,
)
from parametri_tecnici import SOGLIA_OFFICINA_KW  # noqa: E402


def schema_data(payload) -> Dict[str, Any]:
    if hasattr(payload, "model_dump"):
        return payload.model_dump()
    return payload.dict()


def period_months(periodo: str) -> List[int]:
    if periodo == "SEM1":
        return list(range(1, 7))
    if periodo == "SEM2":
        return list(range(7, 13))
    return list(range(1, 13))


def ensure_periodo_dichiarativo(anno_imposta: int, periodo: str) -> None:
    if periodo not in {"ANNO", "SEM1", "SEM2"}:
        raise HTTPException(status_code=422, detail="Periodo non valido.")
    if not periodo_previsto_da_regime(anno_imposta, periodo):
        raise HTTPException(
            status_code=422,
            detail=(
                "Periodo non coerente col regime dichiarativo: annuale solo fino al 2025; "
                "dal 2026 solo SEM1/SEM2."
            ),
        )


def default_regime_fiscale(tipo: str, potenza_kw: float) -> str:
    if (tipo or "").upper() == "FV" and potenza_kw > SOGLIA_OFFICINA_KW:
        return REGIME_FISCALE_DEFAULT_FV
    return REGIME_FISCALE_ASSOGGETTATO


def ensure_regime_fiscale(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    if value not in REGIMI_FISCALI:
        raise HTTPException(status_code=422, detail="Regime fiscale non valido.")
    return value


def ensure_canale_invio(value: Optional[str]) -> str:
    canale = (value or CANALE_INVIO_DEFAULT).strip().lower()
    if canale in {"manuale", "spid_cliente"}:
        return "spid_cliente"
    if canale == "s2s":
        return "s2s"
    raise HTTPException(status_code=422, detail="Canale invio non valido.")


def transmission_meta(record: models.Dichiarazione) -> DichiarazioneMeta:
    return DichiarazioneMeta(
        dichiarazione_id=record.id,
        anno_imposta=record.anno_imposta,
        periodo=record.periodo,
        titolare_denominazione=record.titolare.denominazione,
        codice_ditta_adm=record.titolare.codice_ditta_adm,
        canale_invio=record.canale_invio,
    )


def startup_db() -> None:
    init_db()
    session = next(get_session())
    try:
        seed_initial_data(session)
    finally:
        session.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    startup_db()
    yield


app = FastAPI(title="Vivergia Dogane API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(PORTAL_ORIGINS),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/portal-static", StaticFiles(directory=str(BASE_DIR / "backend" / "static")), name="portal-static")
app.include_router(portal_router)


def current_user(
    session: Session = Depends(get_session),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_user_id: Optional[int] = Header(default=None, alias="X-User-Id"),
    x_user_role: Optional[str] = Header(default=None, alias="X-User-Role"),
) -> models.Utente:
    return get_current_user(
        session=session,
        authorization=authorization,
        x_user_id=x_user_id,
        x_user_role=x_user_role,
    )


def user_from_headers(
    session: Session,
    x_user_id: Optional[int],
    x_user_role: Optional[str],
    authorization: Optional[str] = None,
) -> models.Utente:
    return get_current_user(
        session=session,
        authorization=authorization,
        x_user_id=x_user_id,
        x_user_role=x_user_role,
    )


def get_record(session: Session, model, record_id: int):
    item = session.get(model, record_id)
    if not item:
        raise HTTPException(status_code=404, detail="Record non trovato.")
    return item


def parse_snapshot(record: models.Dichiarazione) -> Optional[Dict[str, Any]]:
    if not record.risultato_snapshot:
        return None
    return json.loads(record.risultato_snapshot)


def blocking_open(record: models.Dichiarazione) -> bool:
    return any(not b.risolta for b in record.blocchi)


def scadenza_payload(anno_imposta: int, periodo: str) -> Dict[str, Any]:
    due = scadenza_dichiarazione(anno_imposta, periodo)
    tipo = "dichiarazione_semestrale" if periodo in {"SEM1", "SEM2"} else "dichiarazione_annuale"
    if periodo == "SEM1":
        titolo = f"Dichiarazione semestrale 1° semestre {anno_imposta}"
    elif periodo == "SEM2":
        titolo = f"Dichiarazione semestrale 2° semestre {anno_imposta}"
    else:
        titolo = f"Dichiarazione annuale {anno_imposta}"
    return {
        "tipo": tipo,
        "titolo": titolo,
        "anno_imposta": anno_imposta,
        "periodo": periodo,
        "scadenza": due.isoformat(),
        "scadenza_label": scadenza_dichiarazione_label(anno_imposta, periodo),
        "fonte": FONTE_SCADENZE_DICHIARAZIONE,
    }


def build_scadenzario_payload(
    titolare_id: int,
    dichiarazioni: List[models.Dichiarazione],
    oggi: Optional[date] = None,
) -> Dict[str, Any]:
    today = oggi or date.today()
    entries: List[Dict[str, Any]] = []
    seen_calendar = set()

    def add_entry(anno_imposta: int, periodo: str, origine: str, record: Optional[models.Dichiarazione] = None) -> None:
        payload = scadenza_payload(anno_imposta, periodo)
        due = date.fromisoformat(payload["scadenza"])
        payload["origine"] = origine
        payload["giorni_mancanti"] = (due - today).days
        if record is not None:
            payload["dichiarazione_id"] = record.id
            payload["stato"] = "BLOCCATA" if blocking_open(record) else record.stato
            payload["impianto_id"] = record.impianto_id
        entries.append(payload)

    for record in dichiarazioni:
        if not periodo_previsto_da_regime(record.anno_imposta, record.periodo):
            continue
        add_entry(record.anno_imposta, record.periodo, "dichiarazione", record)
        seen_calendar.add((record.anno_imposta, record.periodo))

    defaults = []
    annual_year = today.year - 1
    if annual_year <= ULTIMO_ANNO_REGIME_ANNUALE:
        defaults.append((annual_year, "ANNO"))
    if today.year >= PRIMO_ANNO_REGIME_SEMESTRALE:
        previous_semester_year = today.year - 1
        if previous_semester_year >= PRIMO_ANNO_REGIME_SEMESTRALE:
            defaults.append((previous_semester_year, "SEM2"))
        defaults.extend([(today.year, "SEM1"), (today.year, "SEM2")])
    for anno_imposta, periodo in defaults:
        if (anno_imposta, periodo) not in seen_calendar:
            add_entry(anno_imposta, periodo, "calendario")

    entries.sort(key=lambda item: (item["scadenza"], item["anno_imposta"], item["periodo"], item.get("dichiarazione_id") or 0))
    upcoming = [item for item in entries if item["giorni_mancanti"] >= 0]
    return {
        "titolare_id": titolare_id,
        "oggi": today.isoformat(),
        "fonte": FONTE_SCADENZE_DICHIARAZIONE,
        "prossima_scadenza": upcoming[0] if upcoming else (entries[-1] if entries else None),
        "scadenze": entries,
    }


def declaration_payload(record: models.Dichiarazione) -> Dict[str, Any]:
    return {
        "id": record.id,
        "titolare_id": record.titolare_id,
        "impianto_id": record.impianto_id,
        "anno_imposta": record.anno_imposta,
        "periodo": record.periodo,
        "acconti_versati_eur": record.acconti_versati_eur,
        "stato": "BLOCCATA" if blocking_open(record) else record.stato,
        "canale_invio": record.canale_invio,
        "regime_fiscale": record.regime_fiscale,
        "scadenza": scadenza_payload(record.anno_imposta, record.periodo),
        "risultato_snapshot": parse_snapshot(record),
        "pdf_ref": record.pdf_ref,
        "xml_ref": record.xml_ref,
        "protocollo_adm": record.protocollo_adm,
        "ricevuta_ref": record.ricevuta_ref,
        "created_at": record.created_at.isoformat(),
        "updated_at": record.updated_at.isoformat(),
        "titolare": titolare_payload(record.titolare),
        "impianto": impianto_payload(record.impianto),
        "letture": [
            {
                "mese": item.mese,
                "prodotta_kwh": item.prodotta_kwh,
                "immessa_kwh": item.immessa_kwh,
                "autoconsumo_kwh": max(0.0, item.prodotta_kwh - item.immessa_kwh),
            }
            for item in sorted(record.letture, key=lambda item: item.mese)
        ],
        "blocchi": [
            {"id": b.id, "tipo": b.tipo, "messaggio": b.messaggio, "risolta": b.risolta}
            for b in record.blocchi
        ],
    }


def titolare_payload(titolare: models.Titolare) -> Dict[str, Any]:
    return {
        "id": titolare.id,
        "denominazione": titolare.denominazione,
        "cf_piva": titolare.cf_piva,
        "codice_ditta_adm": titolare.codice_ditta_adm,
        "sede": titolare.sede,
        "referente": titolare.referente,
        "email": titolare.email,
        "ufficio_adm": titolare.ufficio_adm,
    }


def impianto_payload(impianto: models.Impianto) -> Dict[str, Any]:
    return {
        "id": impianto.id,
        "titolare_id": impianto.titolare_id,
        "pod": impianto.pod,
        "potenza_kw": impianto.potenza_kw,
        "tipo": impianto.tipo,
        "ubicazione": impianto.ubicazione,
        "data_attivazione": impianto.data_attivazione,
        "officina_elettrica": impianto.officina_elettrica,
        "regime": impianto.regime,
        "regime_fiscale": impianto.regime_fiscale,
    }


def ensure_titolare_access(user: models.Utente, titolare_id: int) -> None:
    if user.ruolo == "operatore":
        return
    if user.ruolo == "cliente" and user.titolare_id == titolare_id:
        return
    raise HTTPException(status_code=403, detail="Accesso non autorizzato al cliente.")


def ensure_operator_tool_access(session: Session, user: models.Utente) -> None:
    require_role(user, {"operatore"})
    require_active_subscription(session, user)


def ensure_declaration_access(user: models.Utente, record: models.Dichiarazione) -> None:
    ensure_titolare_access(user, record.titolare_id)


def state_change(
    session: Session,
    record: models.Dichiarazione,
    new_state: str,
    user: models.Utente,
    action: str,
    extra: Optional[Dict[str, Any]] = None,
) -> None:
    before = record.stato
    try:
        verifica_transizione(before, new_state)
    except TransizioneStatoNonValida as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    record.stato = new_state
    record.updated_at = datetime.utcnow()
    audit_event(
        session,
        "Dichiarazione",
        record.id,
        action,
        user.id,
        {"stato_prima": before, "stato_dopo": new_state, **(extra or {})},
    )


@app.get("/")
def root():
    return RedirectResponse("/portal/login")


@app.get("/portale.html")
def unified_portal():
    return FileResponse(BASE_DIR / "portale.html")


@app.get("/api/portal/cases/via-bidone")
def unified_portal_case(
    request: Request,
    session: Session = Depends(get_session),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
):
    raw_cookie = request.cookies.get("vivergia_session")
    user = user_from_bearer(session, authorization or (f"Bearer {raw_cookie}" if raw_cookie else None))
    if not user:
        raise HTTPException(status_code=401, detail="Autenticazione richiesta.")
    if user.ruolo == "operatore":
        require_active_subscription(session, user)
    return build_unified_portal_case()


@app.get("/area-clienti.html")
def area_clienti():
    return FileResponse(BASE_DIR / "area-clienti.html")


@app.get("/beachhead-dogane.html")
def beachhead_dogane():
    return FileResponse(BASE_DIR / "beachhead-dogane.html")


@app.get("/health")
def health():
    return {
        "ok": True,
        "service": "vivergia-dogane",
        "channel": CANALE_INVIO_DEFAULT,
        "seed_mode": SEED_MODE,
        "dev_host": DEV_HOST,
        "dev_port": DEV_PORT,
    }


@app.get("/parametri-fiscali")
def parametri_fiscali():
    return {
        "aliquota_accisa_eur_mwh": float(ALIQUOTA_ACCISA_EUR_MWH),
        "diritto_licenza_annuo_eur": float(DIRITTO_LICENZA_ANNUO_EUR),
        "diritto_licenza_stato": DIRITTO_LICENZA_STATO,
        "esenzione_autoconsumo_kwh": float(ESENZIONE_AUTOCONSUMO_KWH),
        "regimi_fiscali": list(REGIMI_FISCALI),
        "regime_fiscale_default_fv": REGIME_FISCALE_DEFAULT_FV,
        "placeholder": PARAMETRI_FISCALI_PLACEHOLDER,
        "nota": NOTA_PARAMETRI_FISCALI,
        "scadenze": {
            "annuale": "31/03",
            "sem1": "30/09",
            "sem2": "31/03 anno successivo",
            "fonte": FONTE_SCADENZE_DICHIARAZIONE,
        },
        "regime_dichiarativo": {
            "ultimo_anno_annuale": ULTIMO_ANNO_REGIME_ANNUALE,
            "primo_anno_semestrale": PRIMO_ANNO_REGIME_SEMESTRALE,
        },
    }


@app.post("/auth/login")
def login(payload: schemas.AuthLoginInput, session: Session = Depends(get_session)):
    user = session.query(models.Utente).filter(models.Utente.email == payload.email).first()
    if not user or not user.hash_pw or not verify_password(payload.password, user.hash_pw):
        raise HTTPException(status_code=401, detail="Credenziali non valide.")
    raw_token, token = create_session_token(session, user)
    session.commit()
    return {
        "access_token": raw_token,
        "token_type": "bearer",
        "expires_at": token.expires_at.isoformat(),
        "user": {"id": user.id, "email": user.email, "ruolo": user.ruolo, "titolare_id": user.titolare_id},
    }


@app.post("/auth/logout")
def logout(
    user: models.Utente = Depends(current_user),
    session: Session = Depends(get_session),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
):
    if not authorization:
        return {"ok": True}
    raw = authorization.split(" ", 1)[1] if " " in authorization else authorization
    token = session.query(models.SessionToken).filter(models.SessionToken.token_hash == token_digest(raw)).first()
    if token and token.user_id == user.id:
        token.revoked_at = datetime.utcnow()
        audit_event(session, "Utente", user.id, "LOGOUT", user.id, {"token_id": token.id})
        session.commit()
    return {"ok": True}


@app.post("/auth/users")
def create_user(
    payload: schemas.UtenteCreate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    if payload.ruolo not in {"cliente", "operatore"}:
        raise HTTPException(status_code=422, detail="Ruolo non valido.")
    if payload.titolare_id:
        get_record(session, models.Titolare, payload.titolare_id)
    existing = session.query(models.Utente).filter(models.Utente.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email gia' registrata.")
    item = models.Utente(
        email=payload.email,
        ruolo=payload.ruolo,
        titolare_id=payload.titolare_id,
        hash_pw=hash_password(payload.password),
    )
    session.add(item)
    session.flush()
    audit_event(session, "Utente", item.id, "CREA_UTENTE", user.id, {"email": item.email, "ruolo": item.ruolo, "titolare_id": item.titolare_id})
    session.commit()
    return {"id": item.id, "email": item.email, "ruolo": item.ruolo, "titolare_id": item.titolare_id}


@app.get("/abbonamenti/piani")
def subscription_plans():
    """Listino configurabile; espone solo canoni fissi, senza pratiche o percentuali."""
    return plans_config()


@app.post("/auth/register/professionista")
def register_professionista(payload: schemas.ProfessionistaRegistration, session: Session = Depends(get_session)):
    if session.query(models.Utente).filter(models.Utente.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email gia' registrata.")
    selected = plan(payload.piano_codice)
    fixed_price(selected, payload.periodo)
    user = models.Utente(
        email=payload.email,
        ruolo="operatore",
        hash_pw=hash_password(payload.password),
        regime_fiscale_dichiarato=payload.regime_fiscale_dichiarato,
        forma_soggetto_dichiarata=payload.forma_soggetto_dichiarata,
    )
    session.add(user)
    session.flush()
    subscription = models.Abbonamento(
        user_id=user.id,
        piano_codice=selected["codice"],
        periodo=payload.periodo,
        canone_mensile_eur=selected.get("canone_mensile_eur"),
        canone_annuo_eur=selected.get("canone_annuo_eur"),
        stato=STATO_IN_ATTESA,
    )
    session.add(subscription)
    session.flush()
    audit_event(session, "Abbonamento", subscription.id, "REGISTRA_PROFESSIONISTA", user.id, {"piano": selected["codice"], "periodo": payload.periodo, "canone_fisso": True})
    session.commit()
    return {"user": {"id": user.id, "email": user.email, "ruolo": user.ruolo}, "abbonamento": subscription_payload(subscription)}


@app.get("/admin/market/forfettari-overlap")
def forfettari_overlap_report(
    user: models.Utente = Depends(current_user),
    session: Session = Depends(get_session),
):
    require_role(user, {"operatore"})
    return build_overlap_report(session)


@app.get("/abbonamento/me")
def my_subscription(user: models.Utente = Depends(current_user), session: Session = Depends(get_session)):
    return {"abbonamento": subscription_payload(current_subscription(session, user.id))}


@app.post("/abbonamento/mock-pagamento")
def mock_payment(
    payload: schemas.MockPaymentInput,
    user: models.Utente = Depends(current_user),
    session: Session = Depends(get_session),
):
    if not payload.conferma_test:
        raise HTTPException(status_code=422, detail="Confermare esplicitamente il pagamento in test-mode.")
    subscription = current_subscription(session, user.id)
    if subscription is None or subscription.stato != STATO_IN_ATTESA:
        raise HTTPException(status_code=409, detail="Nessun abbonamento in attesa di pagamento.")
    result = payment_provider().confirm(subscription)
    audit_event(session, "Abbonamento", subscription.id, "PAGAMENTO_MOCK_CONFERMATO", user.id, result)
    session.commit()
    return {"test_mode": True, "payment": result, "abbonamento": subscription_payload(subscription)}


@app.get("/portal/motori")
def portal_motors(
    user: models.Utente = Depends(current_user),
    session: Session = Depends(get_session),
):
    require_active_subscription(session, user)
    return {"access": "OK", "motori": ["APE", "FV/Disegni", "Edilizia", "PNRR", "Dogane"], "cartiglio": "BOZZA DA VALIDARE - IL SOFTWARE NON FIRMA"}


@app.get("/portal/dossier")
def portal_dossier(
    user: models.Utente = Depends(current_user),
    session: Session = Depends(get_session),
):
    require_active_subscription(session, user)
    return {"access": "OK", "dossier": "accesso autorizzato", "cartiglio": "BOZZA DA VALIDARE - IL SOFTWARE NON FIRMA"}


@app.post("/intake/dogane")
def dogane_intake(payload: schemas.DoganeIntakeInput, session: Session = Depends(get_session)):
    ensure_periodo_dichiarativo(payload.anno_imposta, payload.periodo)
    if session.query(models.Utente).filter(models.Utente.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email gia' registrata.")
    regime_fiscale = ensure_regime_fiscale(payload.regime_fiscale) or default_regime_fiscale("FV", payload.potenza_kw)

    titolare = models.Titolare(
        denominazione=payload.denominazione,
        cf_piva=payload.cf_piva,
        codice_ditta_adm=payload.codice_ditta_adm,
        sede=payload.sede,
        referente=payload.referente,
        email=payload.email,
        ufficio_adm=payload.ufficio_adm,
    )
    session.add(titolare)
    session.flush()

    user = models.Utente(
        email=payload.email,
        ruolo="cliente",
        hash_pw=hash_password(payload.password),
        titolare_id=titolare.id,
        regime_fiscale_dichiarato=payload.regime_fiscale_dichiarato,
        forma_soggetto_dichiarata=payload.forma_soggetto_dichiarata,
    )
    session.add(user)
    session.flush()

    impianto = models.Impianto(
        titolare_id=titolare.id,
        pod=payload.pod,
        potenza_kw=payload.potenza_kw,
        tipo="FV",
        ubicazione=payload.ubicazione,
        data_attivazione=payload.data_attivazione,
        officina_elettrica=payload.potenza_kw > SOGLIA_OFFICINA_KW,
        regime="autoconsumo+cessione",
        regime_fiscale=regime_fiscale,
    )
    session.add(impianto)
    session.flush()

    dichiarazione = models.Dichiarazione(
        titolare_id=titolare.id,
        impianto_id=impianto.id,
        anno_imposta=payload.anno_imposta,
        periodo=payload.periodo,
        acconti_versati_eur=payload.acconti_versati_eur,
        stato="BOZZA",
        canale_invio=ensure_canale_invio(CANALE_INVIO_DEFAULT),
        regime_fiscale=regime_fiscale,
    )
    session.add(dichiarazione)
    session.flush()

    months = period_months(payload.periodo)
    prod_mese = payload.prodotta_kwh / len(months)
    imm_mese = payload.immessa_kwh / len(months)
    for month in months:
        session.add(
            models.LetturaMese(
                dichiarazione_id=dichiarazione.id,
                mese=month,
                prodotta_kwh=prod_mese,
                immessa_kwh=imm_mese,
            )
        )
    session.flush()
    session.expire(dichiarazione, ["letture"])

    errors = validation_errors(dichiarazione)
    if errors:
        for error in errors:
            session.add(
                models.ValidazioneBloccante(
                    dichiarazione_id=dichiarazione.id,
                    tipo="VALIDAZIONE_MOTORE",
                    messaggio=error,
                    risolta=False,
                )
            )
        state_change(session, dichiarazione, BLOCCATA, user, "INTAKE_BLOCCATO", {"errori": errors})
    else:
        snapshot, pdf_ref, xml_ref = run_calculation(dichiarazione)
        dichiarazione.risultato_snapshot = json.dumps(snapshot, ensure_ascii=False)
        dichiarazione.pdf_ref = pdf_ref
        dichiarazione.xml_ref = xml_ref
        state_change(
            session,
            dichiarazione,
            CALCOLATA,
            user,
            "INTAKE_CALCOLATO",
            {"pdf_ref": pdf_ref, "xml_ref": xml_ref, "snapshot": snapshot},
        )
        state_change(session, dichiarazione, IN_REVISIONE_CLIENTE, user, "INTAKE_IN_REVISIONE_CLIENTE")

    raw_token, token = create_session_token(session, user)
    session.commit()
    session.refresh(dichiarazione)
    return {
        "access_token": raw_token,
        "token_type": "bearer",
        "expires_at": token.expires_at.isoformat(),
        "user": {"id": user.id, "email": user.email, "ruolo": user.ruolo, "titolare_id": user.titolare_id},
        "dichiarazione": declaration_payload(dichiarazione),
    }


@app.get("/titolari")
def list_titolari(
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    if user.ruolo == "cliente":
        return [titolare_payload(get_record(session, models.Titolare, user.titolare_id))]
    return [titolare_payload(item) for item in session.query(models.Titolare).order_by(models.Titolare.id).all()]


@app.get("/commesse")
def list_commesse(
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    return [commessa_payload(item) for item in session.query(models.Commessa).order_by(models.Commessa.id).all()]


@app.post("/commesse")
def create_commessa_endpoint(
    payload: schemas.CommessaCreate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    try:
        item = create_commessa(session, schema_data(payload), user.id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    session.commit()
    session.refresh(item)
    return commessa_payload(item)


@app.post("/commesse/import")
async def import_commesse_endpoint(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    if file.filename is None:
        raise HTTPException(status_code=422, detail="Nome file mancante.")
    try:
        cases = parse_import(await file.read(), file.filename)
        if not isinstance(cases, list):
            raise ValueError("Il JSON deve contenere una lista o la chiave casi.")
        records = [create_commessa(session, case, user.id) for case in cases]
    except (ValueError, json.JSONDecodeError) as exc:
        session.rollback()
        raise HTTPException(status_code=422, detail=str(exc))
    session.commit()
    return {"importate": len(records), "commesse": [commessa_payload(item) for item in records]}


@app.post("/commesse/{commessa_id}/pratiche")
def generate_pratiche_endpoint(
    commessa_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    commessa = get_record(session, models.Commessa, commessa_id)
    rows = persist_pratiche(session, commessa, user.id)
    session.commit()
    return pratiche_payload(commessa, rows)


@app.get("/commesse/{commessa_id}/pratiche")
def get_pratiche_endpoint(
    commessa_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    commessa = get_record(session, models.Commessa, commessa_id)
    return pratiche_payload(commessa)


@app.post("/commesse/{commessa_id}/preventivi")
def create_preventivo_endpoint(
    commessa_id: int,
    payload: schemas.PreventivoCreate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    commessa = get_record(session, models.Commessa, commessa_id)
    try:
        record = persist_preventivo(session, commessa, schema_data(payload), user.id)
    except (ValueError, TypeError, KeyError) as exc:
        session.rollback()
        raise HTTPException(status_code=422, detail=str(exc))
    session.commit()
    session.refresh(record)
    return preventivo_payload(record)


@app.get("/commesse/{commessa_id}/preventivi")
def list_preventivi_endpoint(
    commessa_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    get_record(session, models.Commessa, commessa_id)
    records = session.query(models.Preventivo).filter_by(commessa_id=commessa_id).order_by(models.Preventivo.versione).all()
    return [preventivo_payload(record) for record in records]


@app.get("/preventivi/{preventivo_id}/pdf")
def get_preventivo_pdf_endpoint(
    preventivo_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    record = get_record(session, models.Preventivo, preventivo_id)
    if not record.pdf_ref:
        raise HTTPException(status_code=404, detail="PDF non disponibile.")
    path = storage.path(record.pdf_ref)
    return FileResponse(path, media_type="application/pdf", filename=path.name)


@app.post("/commesse/{commessa_id}/relazioni-tecniche")
def create_relazione_tecnica_endpoint(
    commessa_id: int,
    payload: schemas.RelazioneTecnicaCreate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    commessa = get_record(session, models.Commessa, commessa_id)
    try:
        record = persist_relazione(session, commessa, schema_data(payload), user.id)
    except (ValueError, TypeError, KeyError) as exc:
        session.rollback()
        raise HTTPException(status_code=422, detail=str(exc))
    session.commit()
    session.refresh(record)
    return relazione_payload(record)


@app.get("/commesse/{commessa_id}/relazioni-tecniche")
def list_relazioni_tecniche_endpoint(
    commessa_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    get_record(session, models.Commessa, commessa_id)
    records = session.query(models.RelazioneTecnica).filter_by(commessa_id=commessa_id).order_by(models.RelazioneTecnica.versione).all()
    return [relazione_payload(record) for record in records]


@app.get("/relazioni-tecniche/{relazione_id}/pdf")
def get_relazione_tecnica_pdf_endpoint(
    relazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    record = get_record(session, models.RelazioneTecnica, relazione_id)
    if not record.pdf_ref:
        raise HTTPException(status_code=404, detail="PDF non disponibile.")
    path = storage.path(record.pdf_ref)
    return FileResponse(path, media_type="application/pdf", filename=path.name)


@app.post("/commesse/{commessa_id}/calcoli-esecutivi")
def create_calcoli_esecutivi_endpoint(
    commessa_id: int,
    payload: schemas.CalcoloEsecutivoCreate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    commessa = get_record(session, models.Commessa, commessa_id)
    record = persist_calcoli(session, commessa, schema_data(payload), user.id)
    session.commit()
    session.refresh(record)
    return calcolo_payload(record)


@app.get("/commesse/{commessa_id}/calcoli-esecutivi")
def list_calcoli_esecutivi_endpoint(
    commessa_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_operator_tool_access(session, user)
    get_record(session, models.Commessa, commessa_id)
    records = session.query(models.CalcoloEsecutivo).filter_by(commessa_id=commessa_id).order_by(models.CalcoloEsecutivo.versione).all()
    return [calcolo_payload(record) for record in records]


@app.get("/titolari/{titolare_id}")
def get_titolare(
    titolare_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_titolare_access(user, titolare_id)
    return titolare_payload(get_record(session, models.Titolare, titolare_id))


@app.post("/titolari")
def create_titolare(
    payload: schemas.TitolareCreate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    data = schema_data(payload)
    item = models.Titolare(**data)
    session.add(item)
    session.flush()
    audit_event(session, "Titolare", item.id, "CREA_TITOLARE", user.id, data)
    session.commit()
    session.refresh(item)
    return titolare_payload(item)


@app.put("/titolari/{titolare_id}")
def update_titolare(
    titolare_id: int,
    payload: schemas.TitolareUpdate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    item = get_record(session, models.Titolare, titolare_id)
    data = {k: v for k, v in schema_data(payload).items() if v is not None}
    before = titolare_payload(item)
    for key, value in data.items():
        setattr(item, key, value)
    audit_event(session, "Titolare", item.id, "AGGIORNA_TITOLARE", user.id, {"prima": before, "dopo": data})
    session.commit()
    session.refresh(item)
    return titolare_payload(item)


@app.delete("/titolari/{titolare_id}")
def delete_titolare(
    titolare_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    item = get_record(session, models.Titolare, titolare_id)
    has_imp = session.query(models.Impianto).filter(models.Impianto.titolare_id == titolare_id).first()
    has_dic = session.query(models.Dichiarazione).filter(models.Dichiarazione.titolare_id == titolare_id).first()
    if has_imp or has_dic:
        raise HTTPException(status_code=409, detail="Titolare collegato a impianti o dichiarazioni: cancellazione bloccata.")
    audit_event(session, "Titolare", item.id, "ELIMINA_TITOLARE", user.id, titolare_payload(item))
    session.delete(item)
    session.commit()
    return {"ok": True}


@app.get("/impianti")
def list_impianti(
    titolare_id: Optional[int] = None,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    if user.ruolo == "cliente":
        titolare_id = user.titolare_id
    query = session.query(models.Impianto)
    if titolare_id is not None:
        ensure_titolare_access(user, titolare_id)
        query = query.filter(models.Impianto.titolare_id == titolare_id)
    return [impianto_payload(item) for item in query.order_by(models.Impianto.id).all()]


@app.get("/impianti/{impianto_id}")
def get_impianto(
    impianto_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    item = get_record(session, models.Impianto, impianto_id)
    ensure_titolare_access(user, item.titolare_id)
    return impianto_payload(item)


@app.post("/impianti")
def create_impianto(
    payload: schemas.ImpiantoCreate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    get_record(session, models.Titolare, payload.titolare_id)
    data = schema_data(payload)
    data["regime_fiscale"] = ensure_regime_fiscale(data.get("regime_fiscale")) or default_regime_fiscale(
        data.get("tipo", "FV"),
        data["potenza_kw"],
    )
    item = models.Impianto(**data)
    session.add(item)
    session.flush()
    audit_event(session, "Impianto", item.id, "CREA_IMPIANTO", user.id, data)
    session.commit()
    session.refresh(item)
    return impianto_payload(item)


@app.put("/impianti/{impianto_id}")
def update_impianto(
    impianto_id: int,
    payload: schemas.ImpiantoUpdate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    item = get_record(session, models.Impianto, impianto_id)
    data = {k: v for k, v in schema_data(payload).items() if v is not None}
    if "titolare_id" in data:
        get_record(session, models.Titolare, data["titolare_id"])
    if "regime_fiscale" in data:
        ensure_regime_fiscale(data["regime_fiscale"])
    before = impianto_payload(item)
    for key, value in data.items():
        setattr(item, key, value)
    audit_event(session, "Impianto", item.id, "AGGIORNA_IMPIANTO", user.id, {"prima": before, "dopo": data})
    session.commit()
    session.refresh(item)
    return impianto_payload(item)


@app.delete("/impianti/{impianto_id}")
def delete_impianto(
    impianto_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    item = get_record(session, models.Impianto, impianto_id)
    has_dic = session.query(models.Dichiarazione).filter(models.Dichiarazione.impianto_id == impianto_id).first()
    if has_dic:
        raise HTTPException(status_code=409, detail="Impianto collegato a dichiarazioni: cancellazione bloccata.")
    audit_event(session, "Impianto", item.id, "ELIMINA_IMPIANTO", user.id, impianto_payload(item))
    session.delete(item)
    session.commit()
    return {"ok": True}


@app.get("/contatori")
def list_contatori(
    impianto_id: Optional[int] = None,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    query = session.query(models.Contatore)
    if impianto_id is not None:
        imp = get_record(session, models.Impianto, impianto_id)
        ensure_titolare_access(user, imp.titolare_id)
        query = query.filter(models.Contatore.impianto_id == impianto_id)
    elif user.ruolo == "cliente":
        ids = [i.id for i in session.query(models.Impianto).filter(models.Impianto.titolare_id == user.titolare_id).all()]
        query = query.filter(models.Contatore.impianto_id.in_(ids))
    return [{"id": c.id, "impianto_id": c.impianto_id, "matricola": c.matricola, "tipo": c.tipo, "note": c.note} for c in query.order_by(models.Contatore.id).all()]


@app.get("/contatori/{contatore_id}")
def get_contatore(
    contatore_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    item = get_record(session, models.Contatore, contatore_id)
    ensure_titolare_access(user, item.impianto.titolare_id)
    return {"id": item.id, "impianto_id": item.impianto_id, "matricola": item.matricola, "tipo": item.tipo, "note": item.note}


@app.post("/contatori")
def create_contatore(
    payload: schemas.ContatoreCreate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    get_record(session, models.Impianto, payload.impianto_id)
    data = schema_data(payload)
    item = models.Contatore(**data)
    session.add(item)
    session.flush()
    audit_event(session, "Contatore", item.id, "CREA_CONTATORE", user.id, data)
    session.commit()
    return {"id": item.id, **data}


@app.put("/contatori/{contatore_id}")
def update_contatore(
    contatore_id: int,
    payload: schemas.ContatoreUpdate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    item = get_record(session, models.Contatore, contatore_id)
    data = {k: v for k, v in schema_data(payload).items() if v is not None}
    if "impianto_id" in data:
        get_record(session, models.Impianto, data["impianto_id"])
    before = {"id": item.id, "impianto_id": item.impianto_id, "matricola": item.matricola, "tipo": item.tipo, "note": item.note}
    for key, value in data.items():
        setattr(item, key, value)
    audit_event(session, "Contatore", item.id, "AGGIORNA_CONTATORE", user.id, {"prima": before, "dopo": data})
    session.commit()
    return {"id": item.id, "impianto_id": item.impianto_id, "matricola": item.matricola, "tipo": item.tipo, "note": item.note}


@app.delete("/contatori/{contatore_id}")
def delete_contatore(
    contatore_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    item = get_record(session, models.Contatore, contatore_id)
    before = {"id": item.id, "impianto_id": item.impianto_id, "matricola": item.matricola, "tipo": item.tipo, "note": item.note}
    audit_event(session, "Contatore", item.id, "ELIMINA_CONTATORE", user.id, before)
    session.delete(item)
    session.commit()
    return {"ok": True}


@app.post("/dichiarazioni")
def create_dichiarazione(
    payload: schemas.DichiarazioneCreate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    ensure_periodo_dichiarativo(payload.anno_imposta, payload.periodo)
    get_record(session, models.Titolare, payload.titolare_id)
    impianto = get_record(session, models.Impianto, payload.impianto_id)
    data = schema_data(payload)
    data["regime_fiscale"] = ensure_regime_fiscale(data.get("regime_fiscale")) or impianto.regime_fiscale
    data["canale_invio"] = ensure_canale_invio(data.get("canale_invio"))
    item = models.Dichiarazione(**data)
    session.add(item)
    session.flush()
    audit_event(session, "Dichiarazione", item.id, "CREA_BOZZA", user.id, {**data, "stato_dopo": BOZZA})
    session.commit()
    session.refresh(item)
    return declaration_payload(item)


@app.get("/dichiarazioni")
def list_dichiarazioni(
    titolare_id: Optional[int] = None,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    if user.ruolo == "cliente":
        titolare_id = user.titolare_id
    query = session.query(models.Dichiarazione)
    if titolare_id is not None:
        ensure_titolare_access(user, titolare_id)
        query = query.filter(models.Dichiarazione.titolare_id == titolare_id)
    return [declaration_payload(item) for item in query.order_by(models.Dichiarazione.id.desc()).all()]


@app.put("/dichiarazioni/{dichiarazione_id}")
def update_dichiarazione(
    dichiarazione_id: int,
    payload: schemas.DichiarazioneUpdate,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    if record.stato not in STATI_MODIFICABILI:
        raise HTTPException(status_code=409, detail="Dichiarazione gia' in revisione/invio: modifica bloccata.")
    data = {k: v for k, v in schema_data(payload).items() if v is not None}
    next_anno = data.get("anno_imposta", record.anno_imposta)
    next_periodo = data.get("periodo", record.periodo)
    ensure_periodo_dichiarativo(next_anno, next_periodo)
    if "regime_fiscale" in data:
        ensure_regime_fiscale(data["regime_fiscale"])
    if "canale_invio" in data:
        data["canale_invio"] = ensure_canale_invio(data["canale_invio"])
    before = declaration_payload(record)
    for key, value in data.items():
        setattr(record, key, value)
    if data:
        for block in record.blocchi:
            block.risolta = True
        record.risultato_snapshot = None
        record.pdf_ref = None
        record.xml_ref = None
        if record.stato != BOZZA:
            state_change(
                session,
                record,
                BOZZA,
                user,
                "AGGIORNA_DICHIARAZIONE_RIAPRE_BOZZA",
                {"prima": before, "dopo": data},
            )
        else:
            record.updated_at = datetime.utcnow()
            audit_event(session, "Dichiarazione", record.id, "AGGIORNA_DICHIARAZIONE", user.id, {"prima": before, "dopo": data})
    else:
        record.updated_at = datetime.utcnow()
        audit_event(session, "Dichiarazione", record.id, "AGGIORNA_DICHIARAZIONE", user.id, {"prima": before, "dopo": data})
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.post("/dichiarazioni/{dichiarazione_id}/annulla")
def annulla_dichiarazione(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    state_change(session, record, "ANNULLATA", user, "ANNULLA_DICHIARAZIONE")
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.post("/dichiarazioni/{dichiarazione_id}/letture")
def upsert_letture(
    dichiarazione_id: int,
    payload: schemas.LettureUpsert,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    if record.stato not in STATI_MODIFICABILI:
        raise HTTPException(status_code=409, detail="Dichiarazione gia' in revisione/invio: letture bloccate.")
    existing = {item.mese: item for item in record.letture}
    for item in payload.letture:
        data = schema_data(item)
        if item.mese in existing:
            existing[item.mese].prodotta_kwh = item.prodotta_kwh
            existing[item.mese].immessa_kwh = item.immessa_kwh
        else:
            session.add(models.LetturaMese(dichiarazione_id=record.id, **data))
    for block in record.blocchi:
        block.risolta = True
    record.risultato_snapshot = None
    record.pdf_ref = None
    record.xml_ref = None
    if record.stato != BOZZA:
        state_change(
            session,
            record,
            BOZZA,
            user,
            "UPSERT_LETTURE_RIAPRE_BOZZA",
            schema_data(payload),
        )
    else:
        record.updated_at = datetime.utcnow()
        audit_event(session, "Dichiarazione", record.id, "UPSERT_LETTURE", user.id, schema_data(payload))
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.post("/dichiarazioni/{dichiarazione_id}/calcola")
def calcola_dichiarazione(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    if record.stato not in STATI_CALCOLABILI:
        raise HTTPException(status_code=409, detail="Calcolo consentito solo da BOZZA, BLOCCATA o CALCOLATA.")

    for block in record.blocchi:
        block.risolta = True
    errors = validation_errors(record)
    if errors:
        for error in errors:
            session.add(
                models.ValidazioneBloccante(
                    dichiarazione_id=record.id,
                    tipo="VALIDAZIONE_MOTORE",
                    messaggio=error,
                    risolta=False,
                )
            )
        state_change(session, record, "BLOCCATA", user, "CALCOLO_BLOCCATO", {"errori": errors})
        session.commit()
        session.refresh(record)
        return declaration_payload(record)

    snapshot, pdf_ref, xml_ref = run_calculation(record)
    record.risultato_snapshot = json.dumps(snapshot, ensure_ascii=False)
    record.pdf_ref = pdf_ref
    record.xml_ref = xml_ref
    state_change(
        session,
        record,
        "CALCOLATA",
        user,
        "CALCOLA_GENERA_ARTEFATTI",
        {"pdf_ref": pdf_ref, "xml_ref": xml_ref, "snapshot": snapshot},
    )
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.post("/validazioni/{validazione_id}/risolvi")
def risolvi_validazione(
    validazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    block = get_record(session, models.ValidazioneBloccante, validazione_id)
    record = get_record(session, models.Dichiarazione, block.dichiarazione_id)
    block.risolta = True
    extra = {"validazione_id": block.id, "messaggio": block.messaggio}
    if not blocking_open(record) and record.stato == BLOCCATA:
        state_change(session, record, BOZZA, user, "RISOLVI_VALIDAZIONE_BLOCCANTE", extra)
    else:
        record.updated_at = datetime.utcnow()
        audit_event(session, "Dichiarazione", record.id, "RISOLVI_VALIDAZIONE_BLOCCANTE", user.id, extra)
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.post("/dichiarazioni/{dichiarazione_id}/invia-al-cliente")
def invia_al_cliente(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    if record.stato != "CALCOLATA":
        raise HTTPException(status_code=409, detail="La dichiarazione deve essere CALCOLATA.")
    state_change(session, record, "IN_REVISIONE_CLIENTE", user, "INVIA_AL_CLIENTE")
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.post("/dichiarazioni/{dichiarazione_id}/conferma")
def conferma_cliente(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"cliente"})
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    ensure_declaration_access(user, record)
    if record.stato != "IN_REVISIONE_CLIENTE":
        raise HTTPException(status_code=409, detail="La dichiarazione deve essere IN_REVISIONE_CLIENTE.")
    state_change(session, record, "CONFERMATA", user, "CONFERMA_CLIENTE")
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.post("/dichiarazioni/{dichiarazione_id}/segna-inviata")
async def segna_inviata_spid(
    dichiarazione_id: int,
    request: Request,
    protocollo_adm: Optional[str] = None,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"cliente"})
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    ensure_declaration_access(user, record)
    if record.canale_invio != "spid_cliente":
        raise HTTPException(status_code=409, detail="Canale invio non SPID cliente.")
    if record.stato != "CONFERMATA":
        raise HTTPException(status_code=409, detail="La dichiarazione deve essere CONFERMATA.")
    body = await request.body()
    if not body and not protocollo_adm:
        raise HTTPException(status_code=400, detail="Caricare ricevuta o indicare protocollo ADM.")
    if body:
        ref = storage.ref_for(record.id, "ricevuta-spid-cliente.bin")
        storage.path(ref).write_bytes(body)
        record.ricevuta_ref = ref
    if protocollo_adm:
        record.protocollo_adm = protocollo_adm
    state_change(
        session,
        record,
        "INVIATA",
        user,
        "SEGNA_INVIATA_SPID_CLIENTE",
        {"protocollo_adm": protocollo_adm, "ricevuta_ref": record.ricevuta_ref},
    )
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.post("/dichiarazioni/{dichiarazione_id}/ricevuta")
async def upload_ricevuta(
    dichiarazione_id: int,
    file: UploadFile = File(...),
    protocollo_adm: Optional[str] = None,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    ensure_declaration_access(user, record)
    if record.stato not in {CONFERMATA, INVIATA, RICEVUTA_SCARTO}:
        raise HTTPException(status_code=409, detail="Ricevuta caricabile solo dopo conferma o invio.")
    if record.stato == CONFERMATA and record.canale_invio == "spid_cliente" and user.ruolo != "cliente":
        raise HTTPException(status_code=403, detail="Invio SPID cliente: la ricevuta deve essere caricata dal cliente.")
    suffix = Path(file.filename or "ricevuta.bin").suffix or ".bin"
    safe_name = f"ricevuta-adm{suffix}"
    ref = storage.ref_for(record.id, safe_name)
    content = await file.read()
    storage.path(ref).write_bytes(content)
    record.ricevuta_ref = ref
    if protocollo_adm:
        record.protocollo_adm = protocollo_adm
    if record.stato == CONFERMATA:
        state_change(
            session,
            record,
            "INVIATA",
            user,
            "UPLOAD_RICEVUTA_E_SEGNA_INVIATA",
            {"filename": file.filename, "ricevuta_ref": ref, "protocollo_adm": protocollo_adm},
        )
    else:
        record.updated_at = datetime.utcnow()
        audit_event(
            session,
            "Dichiarazione",
            record.id,
            "UPLOAD_RICEVUTA",
            user.id,
            {"filename": file.filename, "ricevuta_ref": ref, "protocollo_adm": protocollo_adm},
        )
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.get("/dichiarazioni/{dichiarazione_id}/ricevuta")
def get_ricevuta(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    ensure_declaration_access(user, record)
    if not record.ricevuta_ref:
        raise HTTPException(status_code=404, detail="Ricevuta non caricata.")
    return FileResponse(storage.path(record.ricevuta_ref), filename=Path(record.ricevuta_ref).name)


@app.post("/dichiarazioni/{dichiarazione_id}/pacchetto-spid")
def prepara_pacchetto_spid(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    ensure_declaration_access(user, record)
    if record.canale_invio != "spid_cliente":
        raise HTTPException(status_code=409, detail="Pacchetto SPID disponibile solo sul canale manuale cliente.")
    if record.stato not in {IN_REVISIONE_CLIENTE, CONFERMATA, INVIATA, RICEVUTA_SCARTO, RICEVUTA_OK}:
        raise HTTPException(status_code=409, detail="Pacchetto SPID disponibile solo dopo l'invio al cliente.")
    if not record.pdf_ref or not record.xml_ref:
        raise HTTPException(status_code=409, detail="PDF/XML non generati.")

    adapter = adapter_for_channel(record.canale_invio)
    package = adapter.prepara_pacchetto(
        storage.path(record.pdf_ref).read_bytes(),
        storage.path(record.xml_ref).read_bytes(),
        transmission_meta(record),
    )
    ref = storage.ref_for(record.id, package.filename)
    storage.path(ref).write_bytes(package.data)
    audit_event(
        session,
        "Dichiarazione",
        record.id,
        "PREPARA_PACCHETTO_SPID",
        user.id,
        {"pacchetto_ref": ref, "manifest": package.manifest},
    )
    session.commit()
    return FileResponse(storage.path(ref), media_type=package.content_type, filename=package.filename)


@app.post("/dichiarazioni/{dichiarazione_id}/trasmetti")
def trasmetti_s2s(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore"})
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    if record.canale_invio != "s2s":
        raise HTTPException(status_code=409, detail="Dichiarazione configurata per canale SPID cliente.")
    if record.stato != "CONFERMATA":
        raise HTTPException(status_code=409, detail="La dichiarazione deve essere CONFERMATA.")
    if not record.xml_ref:
        raise HTTPException(status_code=409, detail="XML non generato.")
    adapter = adapter_for_channel("s2s")
    try:
        outcome = adapter.trasmetti(storage.path(record.xml_ref).read_bytes(), transmission_meta(record))
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc))
    if not outcome.trasmesso:
        raise HTTPException(status_code=503, detail=outcome.messaggio)
    record.id_trasmissione = outcome.id_trasmissione
    state_change(session, record, "INVIATA", user, "TRASMETTI_S2S", outcome.__dict__)
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.post("/dichiarazioni/{dichiarazione_id}/esito")
def registra_esito(
    dichiarazione_id: int,
    payload: schemas.EsitoInput,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    require_role(user, {"operatore", "cliente"})
    if payload.esito not in {"RICEVUTA_OK", "RICEVUTA_SCARTO"}:
        raise HTTPException(status_code=422, detail="Esito non valido.")
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    ensure_declaration_access(user, record)
    if record.stato != "INVIATA":
        raise HTTPException(status_code=409, detail="La dichiarazione deve essere INVIATA.")
    record.protocollo_adm = payload.protocollo_adm or record.protocollo_adm
    record.ricevuta_ref = payload.ricevuta_ref or record.ricevuta_ref
    state_change(session, record, payload.esito, user, "REGISTRA_ESITO_ADM", schema_data(payload))
    session.commit()
    session.refresh(record)
    return declaration_payload(record)


@app.get("/dichiarazioni/{dichiarazione_id}")
def get_dichiarazione(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    ensure_declaration_access(user, record)
    return declaration_payload(record)


@app.get("/dichiarazioni/{dichiarazione_id}/pdf")
def get_pdf(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    ensure_declaration_access(user, record)
    if not record.pdf_ref:
        raise HTTPException(status_code=404, detail="PDF non generato.")
    return FileResponse(storage.path(record.pdf_ref), media_type="application/pdf", filename=Path(record.pdf_ref).name)


@app.get("/dichiarazioni/{dichiarazione_id}/xml")
def get_xml(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    ensure_declaration_access(user, record)
    if not record.xml_ref:
        raise HTTPException(status_code=404, detail="XML non generato.")
    return FileResponse(storage.path(record.xml_ref), media_type="application/xml", filename=Path(record.xml_ref).name)


@app.get("/dichiarazioni/{dichiarazione_id}/audit")
def get_audit(
    dichiarazione_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    record = get_record(session, models.Dichiarazione, dichiarazione_id)
    ensure_declaration_access(user, record)
    events = (
        session.query(models.AuditEvent)
        .filter(models.AuditEvent.entita == "Dichiarazione", models.AuditEvent.entita_id == dichiarazione_id)
        .order_by(models.AuditEvent.timestamp.asc(), models.AuditEvent.id.asc())
        .all()
    )
    return [
        {
            "id": e.id,
            "azione": e.azione,
            "attore_utente_id": e.attore_utente_id,
            "timestamp": e.timestamp.isoformat(),
            "payload": json.loads(e.payload_json),
        }
        for e in events
    ]


@app.get("/clienti/{titolare_id}/scadenzario")
def scadenzario(
    titolare_id: int,
    oggi: Optional[date] = None,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_titolare_access(user, titolare_id)
    get_record(session, models.Titolare, titolare_id)
    dichiarazioni = (
        session.query(models.Dichiarazione)
        .filter(models.Dichiarazione.titolare_id == titolare_id)
        .order_by(models.Dichiarazione.anno_imposta.desc(), models.Dichiarazione.id.desc())
        .all()
    )
    return build_scadenzario_payload(titolare_id, dichiarazioni, oggi=oggi)


@app.get("/clienti/{titolare_id}/dashboard")
def cliente_dashboard(
    titolare_id: int,
    session: Session = Depends(get_session),
    user: models.Utente = Depends(current_user),
):
    ensure_titolare_access(user, titolare_id)
    titolare = get_record(session, models.Titolare, titolare_id)
    impianti = session.query(models.Impianto).filter(models.Impianto.titolare_id == titolare_id).all()
    dichiarazioni = (
        session.query(models.Dichiarazione)
        .filter(models.Dichiarazione.titolare_id == titolare_id)
        .order_by(models.Dichiarazione.anno_imposta.desc(), models.Dichiarazione.id.desc())
        .all()
    )
    return {
        "titolare": titolare_payload(titolare),
        "impianti": [impianto_payload(item) for item in impianti],
        "dichiarazioni": [declaration_payload(item) for item in dichiarazioni],
        "scadenzario": build_scadenzario_payload(titolare_id, dichiarazioni),
        "parametri_fiscali": parametri_fiscali(),
    }
