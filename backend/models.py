from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .db import Base


REGIME_FISCALE_RINNOVABILI_USO_ESENTE = "rinnovabili_uso_esente"


class Utente(Base):
    __tablename__ = "utenti"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False, index=True)
    ruolo = Column(String, nullable=False)  # cliente | operatore
    hash_pw = Column(String, nullable=True)
    titolare_id = Column(Integer, ForeignKey("titolari.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    regime_fiscale_dichiarato = Column(String, nullable=True)
    forma_soggetto_dichiarata = Column(String, nullable=True)


class SessionToken(Base):
    __tablename__ = "session_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("utenti.id"), nullable=False)
    token_hash = Column(String, unique=True, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    revoked_at = Column(DateTime, nullable=True)

    user = relationship("Utente")


class WebAuthnCredential(Base):
    """Public FIDO2 credential; biometric material never enters this table."""

    __tablename__ = "webauthn_credentials"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("utenti.id"), nullable=False, index=True)
    credential_id = Column(String, unique=True, nullable=False, index=True)
    public_key = Column(Text, nullable=False)
    sign_count = Column(Integer, nullable=False, default=0)
    device_type = Column(String, nullable=True)
    backed_up = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_used_at = Column(DateTime, nullable=True)

    user = relationship("Utente", backref="webauthn_credentials")


class WebAuthnChallenge(Base):
    """Short-lived one-time server challenge for registration or login."""

    __tablename__ = "webauthn_challenges"

    id = Column(String, primary_key=True)
    user_id = Column(Integer, ForeignKey("utenti.id"), nullable=True, index=True)
    purpose = Column(String, nullable=False)
    challenge = Column(String, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)

    user = relationship("Utente")


class Abbonamento(Base):
    """Accesso a listino con canone fisso, mai legato a pratiche o percentuali."""

    __tablename__ = "abbonamenti"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("utenti.id"), nullable=False, index=True)
    piano_codice = Column(String, nullable=False)
    periodo = Column(String, nullable=False)  # mensile | annuo
    canone_mensile_eur = Column(Float, nullable=True)
    canone_annuo_eur = Column(Float, nullable=True)
    stato = Column(String, nullable=False, default="in_attesa_pagamento")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    paid_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)

    user = relationship("Utente", backref="abbonamenti")


class Commessa(Base):
    """Anagrafica tecnica di progetto; i dati non disponibili restano espliciti."""

    __tablename__ = "commesse"

    id = Column(Integer, primary_key=True)
    codice = Column(String, unique=True, nullable=False, index=True)
    stato = Column(String, nullable=False, default="BOZZA")
    denominazione = Column(String, nullable=False)
    cf_piva = Column(String, nullable=True)
    sede = Column(String, nullable=True)
    referente = Column(String, nullable=True)
    email = Column(String, nullable=True)
    pod = Column(String, nullable=True)
    ubicazione = Column(String, nullable=False)
    tipo_edificio = Column(String, nullable=True)
    potenza_kwp_dc = Column(Float, nullable=True)
    potenza_kw_ac = Column(Float, nullable=False)
    moduli_json = Column(Text, nullable=False, default="{}")
    inverter_json = Column(Text, nullable=False, default="{}")
    accumulo_json = Column(Text, nullable=False, default="{}")
    connessione_json = Column(Text, nullable=False, default="{}")
    regime_fiscale = Column(String, nullable=False)
    classificazione_regime = Column(String, nullable=False)
    fonte_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    pratiche = relationship("PraticaRequisito", back_populates="commessa", cascade="all, delete-orphan")
    preventivi = relationship("Preventivo", back_populates="commessa", cascade="all, delete-orphan")
    relazioni_tecniche = relationship("RelazioneTecnica", back_populates="commessa", cascade="all, delete-orphan")
    calcoli_esecutivi = relationship("CalcoloEsecutivo", back_populates="commessa", cascade="all, delete-orphan")


class PraticaRequisito(Base):
    __tablename__ = "pratiche_requisiti"

    id = Column(Integer, primary_key=True)
    commessa_id = Column(Integer, ForeignKey("commesse.id"), nullable=False, index=True)
    codice = Column(String, nullable=False)
    titolo = Column(String, nullable=False)
    ente = Column(String, nullable=False)
    obbligatoria = Column(Boolean, nullable=False, default=True)
    stato = Column(String, nullable=False, default="DA_AVVIARE")
    chi_firma = Column(String, nullable=False)
    motivazione = Column(Text, nullable=False)
    validazione = Column(String, nullable=False, default="PROVVISORIO / DA VALIDARE")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    commessa = relationship("Commessa", back_populates="pratiche")


class Preventivo(Base):
    """Offerta versionata: input e risultati sono congelati nel JSON di calcolo."""

    __tablename__ = "preventivi"

    id = Column(Integer, primary_key=True)
    commessa_id = Column(Integer, ForeignKey("commesse.id"), nullable=False, index=True)
    versione = Column(Integer, nullable=False, default=1)
    stato = Column(String, nullable=False, default="BOZZA")
    risultato_json = Column(Text, nullable=False)
    pdf_ref = Column(String, nullable=True)
    validazione = Column(String, nullable=False, default="PROVVISORIO / DA VALIDARE")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    commessa = relationship("Commessa", back_populates="preventivi")


class RelazioneTecnica(Base):
    """Relazione generata dal gestionale, sempre soggetta a revisione del perito."""

    __tablename__ = "relazioni_tecniche"

    id = Column(Integer, primary_key=True)
    commessa_id = Column(Integer, ForeignKey("commesse.id"), nullable=False, index=True)
    versione = Column(Integer, nullable=False, default=1)
    stato = Column(String, nullable=False, default="bozza - DA VALIDARE PERITO")
    sezioni_json = Column(Text, nullable=False)
    pdf_ref = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    commessa = relationship("Commessa", back_populates="relazioni_tecniche")


class CalcoloEsecutivo(Base):
    __tablename__ = "calcoli_esecutivi"

    id = Column(Integer, primary_key=True)
    commessa_id = Column(Integer, ForeignKey("commesse.id"), nullable=False, index=True)
    versione = Column(Integer, nullable=False, default=1)
    stato = Column(String, nullable=False, default="PROVVISORIO / DA VALIDARE")
    risultato_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    commessa = relationship("Commessa", back_populates="calcoli_esecutivi")


class Titolare(Base):
    __tablename__ = "titolari"

    id = Column(Integer, primary_key=True)
    denominazione = Column(String, nullable=False)
    cf_piva = Column(String, nullable=False)
    codice_ditta_adm = Column(String, nullable=False)
    sede = Column(String, nullable=False)
    referente = Column(String, nullable=True)
    email = Column(String, nullable=False)
    ufficio_adm = Column(String, nullable=True)

    impianti = relationship("Impianto", back_populates="titolare")


class Impianto(Base):
    __tablename__ = "impianti"

    id = Column(Integer, primary_key=True)
    titolare_id = Column(Integer, ForeignKey("titolari.id"), nullable=False)
    pod = Column(String, nullable=False, index=True)
    potenza_kw = Column(Float, nullable=False)
    tipo = Column(String, nullable=False, default="FV")
    ubicazione = Column(String, nullable=False)
    data_attivazione = Column(String, nullable=False)
    officina_elettrica = Column(Boolean, nullable=False, default=True)
    regime = Column(String, nullable=False, default="autoconsumo+cessione")
    regime_fiscale = Column(String, nullable=False, default=REGIME_FISCALE_RINNOVABILI_USO_ESENTE)

    titolare = relationship("Titolare", back_populates="impianti")
    contatori = relationship("Contatore", back_populates="impianto", cascade="all, delete-orphan")


class Contatore(Base):
    __tablename__ = "contatori"

    id = Column(Integer, primary_key=True)
    impianto_id = Column(Integer, ForeignKey("impianti.id"), nullable=False)
    matricola = Column(String, nullable=False)
    tipo = Column(String, nullable=False)  # M1 | M2 | generale | produzione | scambio
    note = Column(Text, nullable=True)

    impianto = relationship("Impianto", back_populates="contatori")


class Dichiarazione(Base):
    __tablename__ = "dichiarazioni"

    id = Column(Integer, primary_key=True)
    titolare_id = Column(Integer, ForeignKey("titolari.id"), nullable=False)
    impianto_id = Column(Integer, ForeignKey("impianti.id"), nullable=False)
    anno_imposta = Column(Integer, nullable=False)
    periodo = Column(String, nullable=False, default="ANNO")  # ANNO | SEM1 | SEM2
    acconti_versati_eur = Column(Float, nullable=False, default=0.0)
    stato = Column(String, nullable=False, default="BOZZA")
    canale_invio = Column(String, nullable=False, default="spid_cliente")
    regime_fiscale = Column(String, nullable=False, default=REGIME_FISCALE_RINNOVABILI_USO_ESENTE)
    risultato_snapshot = Column(Text, nullable=True)
    pdf_ref = Column(String, nullable=True)
    xml_ref = Column(String, nullable=True)
    protocollo_adm = Column(String, nullable=True)
    ricevuta_ref = Column(String, nullable=True)
    id_trasmissione = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    titolare = relationship("Titolare")
    impianto = relationship("Impianto")
    letture = relationship("LetturaMese", back_populates="dichiarazione", cascade="all, delete-orphan")
    blocchi = relationship("ValidazioneBloccante", back_populates="dichiarazione", cascade="all, delete-orphan")


class LetturaMese(Base):
    __tablename__ = "letture_mese"

    id = Column(Integer, primary_key=True)
    dichiarazione_id = Column(Integer, ForeignKey("dichiarazioni.id"), nullable=False)
    mese = Column(Integer, nullable=False)
    prodotta_kwh = Column(Float, nullable=False)
    immessa_kwh = Column(Float, nullable=False)

    dichiarazione = relationship("Dichiarazione", back_populates="letture")


class ValidazioneBloccante(Base):
    __tablename__ = "validazioni_bloccanti"

    id = Column(Integer, primary_key=True)
    dichiarazione_id = Column(Integer, ForeignKey("dichiarazioni.id"), nullable=False)
    tipo = Column(String, nullable=False)
    messaggio = Column(Text, nullable=False)
    risolta = Column(Boolean, nullable=False, default=False)

    dichiarazione = relationship("Dichiarazione", back_populates="blocchi")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True)
    entita = Column(String, nullable=False)
    entita_id = Column(Integer, nullable=False)
    azione = Column(String, nullable=False)
    attore_utente_id = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    payload_json = Column(Text, nullable=False)
    hash_prev = Column(String, nullable=True)
    hash_self = Column(String, nullable=False, index=True)


class Delega(Base):
    """Mandato per operare per conto del cliente; il documento non e' firmato dal software."""

    __tablename__ = "deleghe_mandati"

    id = Column(String, primary_key=True)
    delegante_id = Column(String, nullable=False, index=True)
    delegato_id = Column(String, nullable=False, index=True)
    ente = Column(String, nullable=False, index=True)
    tipi_pratica_json = Column(Text, nullable=False)
    valida_da = Column(DateTime, nullable=False)
    valida_a = Column(DateTime, nullable=False)
    fonte = Column(String, nullable=False)
    stato = Column(String, nullable=False, default="attiva", index=True)
    documento_ref = Column(String, nullable=True)
    riferimento = Column(String, nullable=True)
    verificata_umanamente = Column(Boolean, nullable=False, default=False)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    revoked_at = Column(DateTime, nullable=True)
