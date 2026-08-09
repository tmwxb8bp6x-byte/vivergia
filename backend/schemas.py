from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class TitolareCreate(BaseModel):
    denominazione: str
    cf_piva: str
    codice_ditta_adm: str
    sede: str
    referente: Optional[str] = None
    email: str
    ufficio_adm: Optional[str] = None


class TitolareUpdate(BaseModel):
    denominazione: Optional[str] = None
    cf_piva: Optional[str] = None
    codice_ditta_adm: Optional[str] = None
    sede: Optional[str] = None
    referente: Optional[str] = None
    email: Optional[str] = None
    ufficio_adm: Optional[str] = None


class ImpiantoCreate(BaseModel):
    titolare_id: int
    pod: str
    potenza_kw: float
    tipo: str = "FV"
    ubicazione: str
    data_attivazione: str
    officina_elettrica: bool = True
    regime: str = "autoconsumo+cessione"
    regime_fiscale: Optional[str] = None


class ImpiantoUpdate(BaseModel):
    titolare_id: Optional[int] = None
    pod: Optional[str] = None
    potenza_kw: Optional[float] = None
    tipo: Optional[str] = None
    ubicazione: Optional[str] = None
    data_attivazione: Optional[str] = None
    officina_elettrica: Optional[bool] = None
    regime: Optional[str] = None
    regime_fiscale: Optional[str] = None


class ContatoreCreate(BaseModel):
    impianto_id: int
    matricola: str
    tipo: str
    note: Optional[str] = None


class ContatoreUpdate(BaseModel):
    impianto_id: Optional[int] = None
    matricola: Optional[str] = None
    tipo: Optional[str] = None
    note: Optional[str] = None


class DichiarazioneCreate(BaseModel):
    titolare_id: int
    impianto_id: int
    anno_imposta: int
    periodo: str = "ANNO"
    acconti_versati_eur: float = 0.0
    canale_invio: Optional[str] = None
    regime_fiscale: Optional[str] = None


class DichiarazioneUpdate(BaseModel):
    anno_imposta: Optional[int] = None
    periodo: Optional[str] = None
    acconti_versati_eur: Optional[float] = None
    canale_invio: Optional[str] = None
    regime_fiscale: Optional[str] = None


class LetturaMeseInput(BaseModel):
    mese: int
    prodotta_kwh: float
    immessa_kwh: float


class LettureUpsert(BaseModel):
    letture: List[LetturaMeseInput]


class EsitoInput(BaseModel):
    esito: str
    protocollo_adm: Optional[str] = None
    ricevuta_ref: Optional[str] = None
    note: Optional[str] = None


class AuthLoginInput(BaseModel):
    email: str
    password: str


class UtenteCreate(BaseModel):
    email: str
    password: str
    ruolo: str
    titolare_id: Optional[int] = None


class ProfessionistaRegistration(BaseModel):
    email: str
    password: str
    piano_codice: str = "pro"
    periodo: str = "mensile"
    regime_fiscale_dichiarato: Optional[str] = None
    forma_soggetto_dichiarata: Optional[str] = None


class MockPaymentInput(BaseModel):
    conferma_test: bool = False


class DoganeIntakeInput(BaseModel):
    denominazione: str
    cf_piva: str
    codice_ditta_adm: str
    email: str
    password: str
    sede: str = "Sede da completare"
    referente: Optional[str] = None
    ufficio_adm: Optional[str] = None
    pod: str
    potenza_kw: float
    ubicazione: str = "Ubicazione da completare"
    data_attivazione: str = "01/01/2026"
    anno_imposta: int
    periodo: str = "ANNO"
    prodotta_kwh: float
    immessa_kwh: float
    acconti_versati_eur: float = 0.0
    regime_fiscale: Optional[str] = None
    regime_fiscale_dichiarato: Optional[str] = None
    forma_soggetto_dichiarata: Optional[str] = None


class APIMessage(BaseModel):
    ok: bool
    message: str
    data: Optional[Dict[str, Any]] = None


class CommessaCreate(BaseModel):
    codice: str
    denominazione: str
    cf_piva: Optional[str] = None
    sede: Optional[str] = None
    referente: Optional[str] = None
    email: Optional[str] = None
    pod: Optional[str] = None
    ubicazione: str
    tipo_edificio: Optional[str] = None
    potenza_kwp_dc: Optional[float] = None
    potenza_kw_ac: float
    moduli: Dict[str, Any] = {}
    inverter: Dict[str, Any] = {}
    accumulo: Dict[str, Any] = {}
    connessione: Dict[str, Any] = {}
    regime_fiscale: str = "rinnovabili_uso_esente"
    fonte: Dict[str, Any] = {}


class PreventivoCreate(BaseModel):
    produzione_annua_kwh: Optional[float] = None
    produzione_reale_ancora_kwh: Optional[float] = None
    autoconsumo_ratio: float
    autoconsumo_ratio_con_accumulo: Optional[float] = None
    costo_fv_eur_kwp: Optional[float] = None
    costo_accumulo_eur_kwh: float = 0.0
    accumulo_kwh: float = 0.0
    valore_autoconsumo_eur_kwh: float
    valore_immessa_eur_kwh: float
    costi_annui_eur: float = 0.0
    anni_simulazione: int = 20
    sal_quote: Dict[str, float] = {"acconto": 0.30, "avanzamento": 0.40, "saldo": 0.30}


class RelazioneTecnicaCreate(BaseModel):
    produzione_annua_kwh: Optional[float] = None
    note_perito: Optional[str] = None


class CalcoloEsecutivoCreate(BaseModel):
    temperatura_min_c: float = -10.0
    temperatura_max_c: float = 70.0
