from datetime import datetime, timedelta
from typing import Dict, Iterable, Optional

from sqlalchemy.orm import Session

from . import models
from .config import MOTORE_DOGANE_DIR, SEED_MODE
from .officina_fixtures import OFFICINA_FV_FIXTURES, fixture_to_seed_case
from .security import hash_password
from .abbonamenti import STATO_ATTIVO, plan

import sys

if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))

from parametri_fiscali import REGIME_FISCALE_ASSOGGETTATO, REGIME_FISCALE_RINNOVABILI_USO_ESENTE  # noqa: E402


SEED_OPERATOR_EMAIL = "operatore@vivergia.local"
SEED_CLIENT_EMAIL = "cliente.demo@vivergia.local"
SEED_PASSWORD_OPERATORE = "demo-operatore"
SEED_PASSWORD_CLIENTE = "demo-cliente"


SYNTHETIC_ANNUAL_CASE = {
    "key": "sintetico-45kw-annuale",
    "denominazione": "SINTETICO - Officina assoggettata 45 kW annuale",
    "cf_piva": "00000000000",
    "codice_ditta_adm": "TOE45000C",
    "sede": "Seed tecnico Vivergia - dati non reali",
    "referente": "Seed Vivergia",
    "email": SEED_CLIENT_EMAIL,
    "ufficio_adm": "ADM Seed",
    "pod": "IT001E00SYNTH45",
    "potenza_kw": 45.0,
    "tipo": "ASSOGGETTATO",
    "ubicazione": "Seed tecnico Vivergia - officina sintetica >20 kW",
    "data_attivazione": "01/01/2025",
    "officina_elettrica": True,
    "regime": "autoconsumo+cessione",
    "regime_fiscale": REGIME_FISCALE_ASSOGGETTATO,
    "anno_imposta": 2025,
    "periodo": "ANNO",
    "acconti_versati_eur": 0.0,
    "letture": [
        {"mese": 1, "prodotta_kwh": 1800.0, "immessa_kwh": 1260.0},
        {"mese": 2, "prodotta_kwh": 2400.0, "immessa_kwh": 1680.0},
        {"mese": 3, "prodotta_kwh": 3600.0, "immessa_kwh": 2520.0},
        {"mese": 4, "prodotta_kwh": 4800.0, "immessa_kwh": 3360.0},
        {"mese": 5, "prodotta_kwh": 6000.0, "immessa_kwh": 4200.0},
        {"mese": 6, "prodotta_kwh": 6600.0, "immessa_kwh": 4620.0},
        {"mese": 7, "prodotta_kwh": 6900.0, "immessa_kwh": 4830.0},
        {"mese": 8, "prodotta_kwh": 6300.0, "immessa_kwh": 4410.0},
        {"mese": 9, "prodotta_kwh": 4800.0, "immessa_kwh": 3360.0},
        {"mese": 10, "prodotta_kwh": 3300.0, "immessa_kwh": 2310.0},
        {"mese": 11, "prodotta_kwh": 2100.0, "immessa_kwh": 1470.0},
        {"mese": 12, "prodotta_kwh": 1500.0, "immessa_kwh": 1050.0},
    ],
}


FV_EXEMPT_ANNUAL_CASE = {
    **SYNTHETIC_ANNUAL_CASE,
    "key": "fv-45kw-rinnovabili-uso-esente",
    "denominazione": "FV ESENTE - Officina rinnovabile 45 kW annuale",
    "codice_ditta_adm": "TOE45001D",
    "email": "fixture.fv-esente@vivergia.local",
    "pod": "IT001E00FVEX45",
    "tipo": "FV",
    "ubicazione": "Seed tecnico Vivergia - FV rinnovabile >20 kW uso esente",
    "regime_fiscale": REGIME_FISCALE_RINNOVABILI_USO_ESENTE,
}

OFFICINA_MULTI_FASCIA_ANNUAL_CASES = [
    fixture_to_seed_case(fixture, 2025, "ANNO")
    for fixture in OFFICINA_FV_FIXTURES
]

OFFICINA_MULTI_FASCIA_SEMESTRALE_DEMO_CASES = [
    fixture_to_seed_case(fixture, 2026, "SEM1")
    for fixture in OFFICINA_FV_FIXTURES
]


UNDER_THRESHOLD_FIXTURES = [
    {
        "key": "dossena",
        "denominazione": "Fixture Dossena - sotto soglia",
        "cf_piva": "00000000000",
        "codice_ditta_adm": "DOS07440A",
        "sede": "Fixture PDF WhatsApp - dati anagrafici oscurati",
        "referente": "Fixture sotto soglia",
        "email": "fixture.dossena@vivergia.local",
        "ufficio_adm": "ADM Fixture",
        "pod": "POD-FIXTURE-DOSSENA",
        "potenza_kw": 7.44,
        "ubicazione": "Fixture Dossena - ubicazione oscurata",
        "data_attivazione": "01/01/2025",
        "letture_mensili": (560.0, 250.0),
    },
    {
        "key": "nata",
        "denominazione": "Fixture Nata Natalino - sotto soglia",
        "cf_piva": "00000000000",
        "codice_ditta_adm": "NAT06340A",
        "sede": "Fixture PDF WhatsApp - dati anagrafici oscurati",
        "referente": "Fixture sotto soglia",
        "email": "fixture.nata@vivergia.local",
        "ufficio_adm": "ADM Fixture",
        "pod": "POD-FIXTURE-NATA",
        "potenza_kw": 6.34,
        "ubicazione": "Fixture Nata Natalino - ubicazione oscurata",
        "data_attivazione": "01/01/2025",
        "letture_mensili": (480.0, 200.0),
    },
    {
        "key": "vercelli",
        "denominazione": "Fixture Vercelli - sotto soglia",
        "cf_piva": "00000000000",
        "codice_ditta_adm": "VER06560A",
        "sede": "Fixture PDF WhatsApp - dati anagrafici oscurati",
        "referente": "Fixture sotto soglia",
        "email": "fixture.vercelli@vivergia.local",
        "ufficio_adm": "ADM Fixture",
        "pod": "POD-FIXTURE-VERCELLI",
        "potenza_kw": 6.56,
        "ubicazione": "Fixture Vercelli - ubicazione oscurata",
        "data_attivazione": "01/01/2025",
        "letture_mensili": (500.0, 260.0),
    },
    {
        "key": "zoagli",
        "denominazione": "Fixture Zoagli Cammarata - sotto soglia",
        "cf_piva": "00000000000",
        "codice_ditta_adm": "ZOA07040A",
        "sede": "Fixture PDF WhatsApp - dati anagrafici oscurati",
        "referente": "Fixture sotto soglia",
        "email": "fixture.zoagli@vivergia.local",
        "ufficio_adm": "ADM Fixture",
        "pod": "POD-FIXTURE-ZOAGLI",
        "potenza_kw": 7.04,
        "ubicazione": "Fixture Zoagli Cammarata - ubicazione oscurata",
        "data_attivazione": "01/01/2025",
        "letture_mensili": (540.0, 240.0),
    },
    {
        "key": "teatro",
        "denominazione": "Fixture Teatro - sotto soglia provvisoria",
        "cf_piva": "00000000000",
        "codice_ditta_adm": "TEA06000A",
        "sede": "Fixture PDF WhatsApp - potenza da completare con OCR/CAD",
        "referente": "Fixture sotto soglia",
        "email": "fixture.teatro@vivergia.local",
        "ufficio_adm": "ADM Fixture",
        "pod": "POD-FIXTURE-TEATRO",
        "potenza_kw": 6.0,
        "ubicazione": "Fixture Teatro - dati tecnici provvisori sotto soglia",
        "data_attivazione": "01/01/2025",
        "letture_mensili": (450.0, 225.0),
    },
    {
        "key": "scali",
        "denominazione": "Fixture Scali - sotto soglia con divergenza",
        "cf_piva": "00000000000",
        "codice_ditta_adm": "SCA06300A",
        "sede": "Fixture PDF WhatsApp - dati anagrafici oscurati",
        "referente": "Fixture sotto soglia",
        "email": "fixture.scali@vivergia.local",
        "ufficio_adm": "ADM Fixture",
        "pod": "POD-FIXTURE-SCALI",
        "potenza_kw": 6.3,
        "ubicazione": "Fixture Scali - divergenza schema/regolamento",
        "data_attivazione": "01/01/2025",
        "letture_mensili": (480.0, 180.0),
    },
]


LEGACY_UNDER_THRESHOLD_CASES = [
    {
        **fixture,
        "tipo": "FV",
        "officina_elettrica": False,
        "regime": "autoconsumo+cessione",
        "regime_fiscale": REGIME_FISCALE_RINNOVABILI_USO_ESENTE,
        "anno_imposta": 2025,
        "periodo": "ANNO",
        "acconti_versati_eur": 0.0,
        "letture": [
            {"mese": month, "prodotta_kwh": fixture["letture_mensili"][0], "immessa_kwh": fixture["letture_mensili"][1]}
            for month in range(1, 13)
        ],
    }
    for fixture in UNDER_THRESHOLD_FIXTURES
]

SEED_CASES = [
    SYNTHETIC_ANNUAL_CASE,
    FV_EXEMPT_ANNUAL_CASE,
    *OFFICINA_MULTI_FASCIA_ANNUAL_CASES,
    *OFFICINA_MULTI_FASCIA_SEMESTRALE_DEMO_CASES,
    *LEGACY_UNDER_THRESHOLD_CASES,
]

DEMO_SEED_CASES = [
    SYNTHETIC_ANNUAL_CASE,
    *OFFICINA_MULTI_FASCIA_SEMESTRALE_DEMO_CASES,
]


def seed_cases_for_mode(mode: Optional[str] = None) -> Iterable[Dict]:
    selected = (mode or SEED_MODE or "full").strip().lower()
    if selected in {"demo", "staging"}:
        return DEMO_SEED_CASES
    return SEED_CASES


def _get_or_create_titolare(session: Session, data: Dict) -> models.Titolare:
    item = session.query(models.Titolare).filter(models.Titolare.codice_ditta_adm == data["codice_ditta_adm"]).first()
    if item:
        return item
    item = models.Titolare(
        denominazione=data["denominazione"],
        cf_piva=data["cf_piva"],
        codice_ditta_adm=data["codice_ditta_adm"],
        sede=data["sede"],
        referente=data["referente"],
        email=data["email"],
        ufficio_adm=data["ufficio_adm"],
    )
    session.add(item)
    session.flush()
    return item


def _get_or_create_impianto(session: Session, titolare_id: int, data: Dict) -> models.Impianto:
    item = session.query(models.Impianto).filter(models.Impianto.pod == data["pod"]).first()
    if item:
        item.regime_fiscale = data["regime_fiscale"]
        return item
    item = models.Impianto(
        titolare_id=titolare_id,
        pod=data["pod"],
        potenza_kw=data["potenza_kw"],
        tipo=data["tipo"],
        ubicazione=data["ubicazione"],
        data_attivazione=data["data_attivazione"],
        officina_elettrica=data["officina_elettrica"],
        regime=data["regime"],
        regime_fiscale=data["regime_fiscale"],
    )
    session.add(item)
    session.flush()
    return item


def _ensure_contatori(session: Session, impianto_id: int) -> None:
    existing = {
        item.tipo
        for item in session.query(models.Contatore).filter(models.Contatore.impianto_id == impianto_id).all()
    }
    contatori = [
        ("M1", "produzione"),
        ("M2", "scambio"),
    ]
    for tipo, note in contatori:
        if tipo not in existing:
            session.add(
                models.Contatore(
                    impianto_id=impianto_id,
                    matricola=f"{tipo}-SEED-{impianto_id}",
                    tipo=tipo,
                    note=note,
                )
            )


def _get_or_create_dichiarazione(session: Session, titolare_id: int, impianto_id: int, data: Dict) -> models.Dichiarazione:
    item = (
        session.query(models.Dichiarazione)
        .filter(
            models.Dichiarazione.titolare_id == titolare_id,
            models.Dichiarazione.impianto_id == impianto_id,
            models.Dichiarazione.anno_imposta == data["anno_imposta"],
            models.Dichiarazione.periodo == data["periodo"],
        )
        .first()
    )
    if item:
        item.regime_fiscale = data["regime_fiscale"]
        return item
    item = models.Dichiarazione(
        titolare_id=titolare_id,
        impianto_id=impianto_id,
        anno_imposta=data["anno_imposta"],
        periodo=data["periodo"],
        acconti_versati_eur=data["acconti_versati_eur"],
        stato="BOZZA",
        canale_invio="spid_cliente",
        regime_fiscale=data["regime_fiscale"],
    )
    session.add(item)
    session.flush()
    return item


def _ensure_letture(session: Session, dichiarazione_id: int, readings: Iterable[Dict]) -> None:
    existing = {
        item.mese: item
        for item in session.query(models.LetturaMese)
        .filter(models.LetturaMese.dichiarazione_id == dichiarazione_id)
        .all()
    }
    for reading in readings:
        if reading["mese"] in existing:
            existing[reading["mese"]].prodotta_kwh = reading["prodotta_kwh"]
            existing[reading["mese"]].immessa_kwh = reading["immessa_kwh"]
        else:
            session.add(models.LetturaMese(dichiarazione_id=dichiarazione_id, **reading))


def _ensure_user(session: Session, email: str, ruolo: str, password: str, titolare_id: Optional[int] = None) -> models.Utente:
    user = session.query(models.Utente).filter(models.Utente.email == email).first()
    if user:
        user.ruolo = ruolo
        if titolare_id is not None:
            user.titolare_id = titolare_id
        if not user.hash_pw:
            user.hash_pw = hash_password(password)
        return user
    user = models.Utente(
        email=email,
        ruolo=ruolo,
        hash_pw=hash_password(password),
        titolare_id=titolare_id,
    )
    session.add(user)
    session.flush()
    return user


def _ensure_demo_subscription(session: Session, user: models.Utente) -> None:
    """Solo per l'account operatore seed: mantiene verdi i test/demo locali."""
    if session.query(models.Abbonamento).filter(models.Abbonamento.user_id == user.id).first():
        return
    selected = plan("pro")
    session.add(models.Abbonamento(
        user_id=user.id,
        piano_codice=selected["codice"],
        periodo="annuo",
        canone_mensile_eur=selected["canone_mensile_eur"],
        canone_annuo_eur=selected["canone_annuo_eur"],
        stato=STATO_ATTIVO,
        paid_at=datetime.utcnow(),
        expires_at=datetime.utcnow() + timedelta(days=3650),
    ))


def seed_initial_data(session: Session, mode: Optional[str] = None) -> None:
    operator = _ensure_user(session, SEED_OPERATOR_EMAIL, "operatore", SEED_PASSWORD_OPERATORE)
    _ensure_demo_subscription(session, operator)
    selected_mode = (mode or SEED_MODE or "full").strip().lower()
    client_case_key = OFFICINA_MULTI_FASCIA_SEMESTRALE_DEMO_CASES[0]["key"] if selected_mode in {"demo", "staging"} else SYNTHETIC_ANNUAL_CASE["key"]

    for case in seed_cases_for_mode(selected_mode):
        titolare = _get_or_create_titolare(session, case)
        impianto = _get_or_create_impianto(session, titolare.id, case)
        _ensure_contatori(session, impianto.id)
        dichiarazione = _get_or_create_dichiarazione(session, titolare.id, impianto.id, case)
        _ensure_letture(session, dichiarazione.id, case["letture"])

        if case["key"] == client_case_key:
            _ensure_user(session, SEED_CLIENT_EMAIL, "cliente", SEED_PASSWORD_CLIENTE, titolare.id)

    session.commit()
