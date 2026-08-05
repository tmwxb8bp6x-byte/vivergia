from decimal import Decimal

from backend.dogane_framework import verifica_framework


def test_framework_sandrigo_confronta_guscio_e_lascia_ad1_al_cliente():
    result = verifica_framework(
        45,
        licenza_adm="IT00VIE03002G",
        diritto_licenza_eur=Decimal("23.24"),
        periodo="ANNO",
    )

    assert result["soglia_officina"]["stato"] == "OBBLIGO_LICENZA"
    assert result["licenza_adm"]["stato"] == "FORMATO_OK"
    assert result["diritto_licenza"]["stato"] == "OK_BENCHMARK"
    assert result["diritto_licenza"]["benchmark_eur"] == 23.24
    assert result["flusso_dichiarazione"]["portale"].endswith("(PUDM)")
    assert result["flusso_dichiarazione"]["invio_automatico"] is False
    assert result["ad1_integrale"]["stato"] == "VUOTO_DA_CLIENTE"


def test_framework_sotto_soglia_non_richiede_licenza():
    result = verifica_framework(20)

    assert result["soglia_officina"]["stato"] == "NON_OFFICINA"
    assert result["licenza_adm"]["stato"] == "NON_RICHIESTA_SOTTO_SOGLIA"
    assert result["diritto_licenza"]["stato"] == "NON_RICHIESTO_SOTTO_SOGLIA"


def test_framework_segnala_formato_e_diritto_divergenti():
    result = verifica_framework(21, licenza_adm="LICENZA-FALSA", diritto_licenza_eur="20.00")

    assert result["licenza_adm"]["stato"] == "VER_FORMATO_LICENZA"
    assert result["diritto_licenza"]["stato"] == "DIVERGENZA_BENCHMARK"
