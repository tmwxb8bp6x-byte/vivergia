import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOTORE = ROOT / "motore-dogane"
sys.path.insert(0, str(MOTORE))

from calcolo import calcola
from modello import Contatore, Dichiarazione, Impianto, MeseEnergia, Titolare
from parametri_fiscali import REGIME_FISCALE_ASSOGGETTATO, REGIME_FISCALE_RINNOVABILI_USO_ESENTE


def titolare():
    return Titolare("TOE12345C", "Rossi Energia S.r.l.", "01234567890", "01234567890", "ADM Torino")


def impianto(potenza=45.0, regime="autoconsumo+cessione", tipo="ASSOGGETTATO", regime_fiscale=REGIME_FISCALE_ASSOGGETTATO):
    return Impianto(potenza, "IT001E00123456", "Torino", "15/03/2022", regime, tipo, regime_fiscale)


def mesi_anno(prodotta=1000, immessa=700):
    return [MeseEnergia(i, prodotta, immessa) for i in range(1, 13)]


def dichiarazione(
    periodo="ANNO",
    mesi=None,
    acconti=0,
    potenza=45.0,
    regime="autoconsumo+cessione",
    tipo="ASSOGGETTATO",
    regime_fiscale=REGIME_FISCALE_ASSOGGETTATO,
):
    return Dichiarazione(
        2025,
        titolare(),
        impianto(potenza=potenza, regime=regime, tipo=tipo, regime_fiscale=regime_fiscale),
        [Contatore("M1", "produzione")],
        mesi if mesi is not None else mesi_anno(),
        periodo=periodo,
        acconti_versati_eur=acconti,
        regime_fiscale=regime_fiscale,
    )


def test_valida_annuale_ok():
    assert dichiarazione().valida() == []


def test_totali_energia():
    d = dichiarazione()
    assert d.tot_prodotta == 12000
    assert d.tot_immessa == 8400
    assert d.tot_autoconsumo == 3600


def test_calcolo_accisa_placeholder():
    r = calcola(dichiarazione())
    assert r.accisa_dovuta_eur == 45.0
    assert r.quota_assoggettata_kwh == 3600.0
    assert r.regime_fiscale == REGIME_FISCALE_ASSOGGETTATO


def test_fv_rinnovabili_uso_esente_accisa_zero():
    d = dichiarazione(tipo="FV", regime_fiscale=REGIME_FISCALE_RINNOVABILI_USO_ESENTE)
    r = calcola(d)
    assert r.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE
    assert r.accisa_dovuta_eur == 0.0
    assert r.diritto_licenza_eur == 0.0
    assert r.quota_assoggettata_kwh == 0.0
    assert list(r.quadri) == ["A_produzione", "G_energia_ceduta_rete"]


def test_saldo_con_acconti():
    r = calcola(dichiarazione(acconti=20))
    assert r.saldo_eur == 25.0
    assert r.diritto_licenza_eur == 23.24
    assert r.diritto_licenza_in_liquidazione is False
    assert r.a_debito is True


def test_semestre_1_senza_diritto_default():
    d = dichiarazione(periodo="SEM1", mesi=[MeseEnergia(i, 1000, 700) for i in range(1, 7)])
    r = calcola(d)
    assert d.valida() == []
    assert r.diritto_licenza_eur == 0.0


def test_semestre_2_valida_mesi_attesi():
    d = dichiarazione(periodo="SEM2", mesi=[MeseEnergia(i, 1000, 700) for i in range(7, 13)])
    assert d.valida() == []


def test_semestre_blocca_mesi_sbagliati():
    d = dichiarazione(periodo="SEM1", mesi=[MeseEnergia(i, 1000, 700) for i in range(7, 13)])
    assert d.valida()


def test_blocca_immessa_maggiore_prodotta():
    d = dichiarazione(mesi=[MeseEnergia(i, 1000, 700) for i in range(1, 12)] + [MeseEnergia(12, 100, 200)])
    assert "immessa" in " ".join(d.valida())


def test_blocca_cessione_totale_con_autoconsumo():
    d = dichiarazione(regime="cessione totale")
    assert "cessione totale" in " ".join(d.valida())


def test_blocca_periodo_non_valido():
    d = dichiarazione(periodo="TRIM1")
    assert "Periodo non valido" in " ".join(d.valida())


def test_sotto_soglia_non_e_blocco_motore():
    d = dichiarazione(potenza=19.5)
    assert d.valida() == []
