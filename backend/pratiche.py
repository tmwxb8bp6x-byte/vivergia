import json
from typing import Any, Dict, List

from . import models
from .audit import audit_event
from .config import MOTORE_DOGANE_DIR
import sys
if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))
from parametri_tecnici import SOGLIA_OFFICINA_KW  # noqa: E402


VALIDAZIONE = "PROVVISORIO / DA VALIDARE"


def _connection(commessa: models.Commessa) -> Dict[str, Any]:
    try:
        return json.loads(commessa.connessione_json or "{}")
    except json.JSONDecodeError:
        return {}


def _accumulo(commessa: models.Commessa) -> Dict[str, Any]:
    try:
        return json.loads(commessa.accumulo_json or "{}")
    except json.JSONDecodeError:
        return {}


def _fonte(commessa: models.Commessa) -> Dict[str, Any]:
    try:
        return json.loads(commessa.fonte_json or "{}")
    except json.JSONDecodeError:
        return {}


def pratiche_per_commessa(commessa: models.Commessa) -> List[Dict[str, Any]]:
    """Matrice v1 kW x connessione x accumulo.

    La matrice produce un set operativo, non sostituisce la verifica del DSO,
    del Comune, del GSE o del professionista firmatario.
    """
    ac = commessa.potenza_kw_ac
    connection = _connection(commessa)
    connection_type = str(connection.get("tipo", "DA_COMPLETARE")).upper()
    storage = _accumulo(commessa)
    has_storage = bool(storage.get("presente"))
    source = _fonte(commessa)
    tipo_edificio = (commessa.tipo_edificio or "").lower()
    profilo_residenziale = "residenz" in tipo_edificio or tipo_edificio == "impianto fv"
    result: List[Dict[str, Any]] = []

    def add(codice: str, titolo: str, ente: str, firmatario: str, motivazione: str,
            obbligatoria: bool = True, stato: str = "DA_AVVIARE") -> None:
        result.append({
            "codice": codice,
            "titolo": titolo,
            "ente": ente,
            "obbligatoria": obbligatoria,
            "stato": stato,
            "chi_firma": firmatario,
            "motivazione": motivazione,
            "validazione": VALIDAZIONE,
        })

    add(
        "RETE_CONNESSIONE",
        "Connessione alla rete / pratica DSO",
        "DSO (Ireti o e-distribuzione: da confermare)",
        "Installatore; professionista se richiesto dal DSO",
        f"Impianto FV connesso in {connection_type}; procedura TICA/Modello Unico da determinare.",
    )
    add(
        "GSE_CONFIGURAZIONE",
        "Configurazione GSE e scelta regime",
        "GSE",
        "Titolare/cliente; professionista per i dati tecnici",
        "Impianto connesso alla rete: verificare RID, autoconsumo, SSP/CACER e misura applicabile.",
    )
    add(
        "GAUDI_ANAGRAFICA",
        "Anagrafica impianto e registrazione GAUDI",
        "Terna / GAUDI",
        "Titolare o delegato",
        "Registrazione tecnica collegata alla connessione e alla configurazione GSE.",
    )
    if not profilo_residenziale:
        add(
            "COMUNE_EDILIZIA",
            "Verifica edilizia e titolo abilitativo",
            "Comune competente",
            "Titolare; professionista quando serve asseverazione",
            "Il titolo dipende da immobile, vincoli, copertura e potenza; selezione automatica non definitiva.",
        )

    if ac > SOGLIA_OFFICINA_KW:
        add(
            "DOGANE_OFFICINA",
            "Dichiarazione officina elettrica / adempimento Dogane",
            "ADM / Dogane",
            "Cliente dichiarante o delegato; Vivergia software",
            "Potenza AC superiore a 20 kW; applicare il regime fiscale classificato dalla Fetta 1.",
        )
        add(
            "PROGETTO_ELETTRICO",
            "Relazione, unifilare e progetto elettrico",
            "Documentazione tecnica",
            "Perito/ingegnere abilitato",
            "Sopra soglia o con connessione complessa: firma professionale separata dal software.",
        )

    if connection_type == "MT":
        add(
            "CABINA_MT",
            "Cabina, trasformatore e protezioni MT",
            "DSO / documentazione tecnica",
            "Perito/ingegnere abilitato",
            "Connessione MT dichiarata; taglia trasformatore e protezioni devono essere completate e verificate.",
        )

    vvf_obbligatoria = ac > SOGLIA_OFFICINA_KW
    if vvf_obbligatoria or "scuol" in tipo_edificio or "teatr" in tipo_edificio:
        add(
            "VVF_SCREENING",
            "Screening prevenzione incendi",
            "Vigili del Fuoco",
            "Professionista antincendio, se soggetto",
            "Screening da verificare: potenza, accumulo e attivita dell'edificio possono richiedere valutazione VVF.",
            obbligatoria=vvf_obbligatoria,
            stato="DA_AVVIARE" if vvf_obbligatoria else "DA_VERIFICARE",
        )

    interface = connection.get("interfaccia")
    if interface or "teatr" in tipo_edificio:
        add(
            "AUTOTEST_DDI",
            "Autotest e regolamento di esercizio DDI CEI 0-21",
            "DSO / documentazione di connessione",
            "Installatore; professionista se richiesto dal DSO",
            "Teatro in BT con interfaccia CEI 0-21: acquisire autotest e regolamento di esercizio.",
        )

    if source.get("m2_non_accise"):
        add(
            "DICHIARAZIONE_M2_NON_ACCISA",
            "Dichiarazione M2 / non accise (non officina)",
            "DSO/GSE o altro destinatario previsto dal modello unico: da confermare",
            "Titolare / professionista",
            "Dichiarazione sostitutiva separata collegata alla Delibera ARERA 361/2023/R/EEL; non è una dichiarazione di officina accise.",
            obbligatoria=True,
            stato="DA_VERIFICARE",
        )

    if has_storage:
        add(
            "ACCUMULO_GSE_DSO",
            "Aggiornamento accumulo presso GSE/DSO",
            "GSE + DSO",
            "Installatore; professionista per schema e protezioni",
            "Accumulo presente: aggiornare configurazione, misure, protezioni e dichiarazioni collegate.",
        )

    return result


def persist_pratiche(session, commessa: models.Commessa, actor_id: int | None = None) -> List[models.PraticaRequisito]:
    session.query(models.PraticaRequisito).filter(models.PraticaRequisito.commessa_id == commessa.id).delete()
    rows = []
    for item in pratiche_per_commessa(commessa):
        row = models.PraticaRequisito(commessa_id=commessa.id, **item)
        session.add(row)
        rows.append(row)
    session.flush()
    audit_event(session, "Commessa", commessa.id, "GENERA_SET_PRATICHE", actor_id, {
        "numero_pratiche": len(rows), "codici": [row.codice for row in rows], "validazione": VALIDAZIONE,
    })
    return rows


def pratiche_payload(commessa: models.Commessa, rows: List[models.PraticaRequisito] | None = None) -> Dict[str, Any]:
    rows = rows if rows is not None else sorted(commessa.pratiche, key=lambda row: row.id)
    return {
        "commessa_id": commessa.id,
        "classificazione_regime": commessa.classificazione_regime,
        "nota": VALIDAZIONE,
        "pratiche": [
            {"id": row.id, "codice": row.codice, "titolo": row.titolo, "ente": row.ente,
             "obbligatoria": row.obbligatoria, "stato": row.stato, "chi_firma": row.chi_firma,
             "motivazione": row.motivazione, "validazione": row.validazione}
            for row in rows
        ],
    }
