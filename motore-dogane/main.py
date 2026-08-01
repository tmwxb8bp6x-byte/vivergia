"""
Vivergia — Motore Dogane · DEMO
Dati di esempio (impianto 45 kW) -> calcolo -> genera PDF + XML.
Esegui:  python3 main.py
"""
from modello import Titolare, Impianto, Contatore, MeseEnergia, Dichiarazione
from calcolo import calcola
from genera import genera_pdf, genera_xml
from parametri_fiscali import REGIME_FISCALE_RINNOVABILI_USO_ESENTE


def dichiarazione_esempio() -> Dichiarazione:
    tit = Titolare(
        codice_ditta="TOE45001D",
        ragione_sociale="Rossi Energia S.r.l.",
        partita_iva="01234567890",
        codice_fiscale="01234567890",
        ufficio_adm="ADM — Ufficio delle Dogane di Torino",
    )
    imp = Impianto(
        potenza_kw=45.0,
        pod="IT001E00123456",
        ubicazione="Via Roma 1, 10121 Torino (TO)",
        data_attivazione="15/03/2022",
        regime="autoconsumo+cessione",
        fonte="FV",
        regime_fiscale=REGIME_FISCALE_RINNOVABILI_USO_ESENTE,
    )
    contatori = [
        Contatore("PROD-778812", "produzione"),
        Contatore("SCAMB-119003", "scambio"),
    ]
    # 12 mesi tipici di un 45 kW (~50.000 kWh/anno), ~30% autoconsumo
    prodotta = [1800, 2400, 3600, 4800, 6000, 6600, 6900, 6300, 4800, 3300, 2100, 1500]
    immessa  = [1260, 1680, 2520, 3360, 4200, 4620, 4830, 4410, 3360, 2310, 1470, 1050]
    mesi = [MeseEnergia(i + 1, prodotta[i], immessa[i]) for i in range(12)]
    return Dichiarazione(2025, tit, imp, contatori, mesi)


def main():
    d = dichiarazione_esempio()

    errori = d.valida()
    if errori:
        print("Avvisi di validazione:")
        for e in errori:
            print("  -", e)

    r = calcola(d)

    genera_pdf(d, r, "dichiarazione_esempio.pdf")
    genera_xml(d, r, "dichiarazione_esempio.xml")

    print("\n=== Dichiarazione", r.anno, "===")
    print(f"  Prodotta      : {r.tot_prodotta_kwh:>10,.0f} kWh")
    print(f"  Immessa       : {r.tot_immessa_kwh:>10,.0f} kWh")
    print(f"  Autoconsumo   : {r.tot_autoconsumo_kwh:>10,.0f} kWh")
    print(f"  Regime fiscale: {r.regime_fiscale}")
    print(f"  Accisa dovuta : €{r.accisa_dovuta_eur:>9,.2f}  (aliquota assoggettato €{r.aliquota_eur_mwh}/MWh)")
    print(f"  Diritto licenza: €{r.diritto_licenza_eur:>8,.2f}")
    print(f"  Saldo          : €{r.saldo_eur:>9,.2f}")
    print("\nGenerati:  dichiarazione_esempio.pdf  +  dichiarazione_esempio.xml")


if __name__ == "__main__":
    main()
