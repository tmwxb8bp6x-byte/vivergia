from sqlalchemy.orm import Session

from . import models
from .security import hash_password


def seed_initial_data(session: Session) -> None:
    if session.query(models.Titolare).first():
        return

    titolare = models.Titolare(
        denominazione="Rossi Energia S.r.l.",
        cf_piva="01234567890",
        codice_ditta_adm="00123A45",
        sede="Via Roma 1, 10121 Torino (TO)",
        referente="Mario Rossi",
        email="cliente.demo@vivergia.local",
        ufficio_adm="ADM - Ufficio delle Dogane di Torino",
    )
    session.add(titolare)
    session.flush()

    impianto = models.Impianto(
        titolare_id=titolare.id,
        pod="IT001E00123456",
        potenza_kw=45.0,
        tipo="FV",
        ubicazione="Via Roma 1, 10121 Torino (TO)",
        data_attivazione="15/03/2022",
        officina_elettrica=True,
        regime="autoconsumo+cessione",
    )
    session.add(impianto)
    session.flush()

    session.add_all(
        [
            models.Contatore(impianto_id=impianto.id, matricola="PROD-778812", tipo="M1", note="produzione"),
            models.Contatore(impianto_id=impianto.id, matricola="SCAMB-119003", tipo="M2", note="scambio"),
        ]
    )

    operator = models.Utente(
        email="operatore@vivergia.local",
        ruolo="operatore",
        hash_pw=hash_password("demo-operatore"),
    )
    client = models.Utente(
        email="cliente.demo@vivergia.local",
        ruolo="cliente",
        hash_pw=hash_password("demo-cliente"),
        titolare_id=titolare.id,
    )
    session.add_all([operator, client])
    session.flush()

    dichiarazione = models.Dichiarazione(
        titolare_id=titolare.id,
        impianto_id=impianto.id,
        anno_imposta=2026,
        periodo="SEM1",
        acconti_versati_eur=50.0,
        stato="BOZZA",
        canale_invio="spid_cliente",
    )
    session.add(dichiarazione)
    session.flush()

    prodotta = [1800, 2400, 3600, 4800, 6000, 6600]
    immessa = [1260, 1680, 2520, 3360, 4200, 4620]
    for i, values in enumerate(zip(prodotta, immessa), start=1):
        prod, imm = values
        session.add(
            models.LetturaMese(
                dichiarazione_id=dichiarazione.id,
                mese=i,
                prodotta_kwh=prod,
                immessa_kwh=imm,
            )
        )

    session.commit()
