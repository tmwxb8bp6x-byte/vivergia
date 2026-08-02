from .parser import ParseResult, parse_datasheet_text


SEEDS = [
    ("JA Solar", "JAM72D40-580", "module", "Pmax580 Vmpp44.02 Impp13.17 Voc51.95 Isc13.84 eff22.5% tPmax-0.29 tVoc-0.26 tIsc+0.046 dim2278x1134x30 31.8kg"),
    ("JA Solar", "JAM54D40-440", "module", "Pmax440 Vmpp32.65 Impp13.48 Voc38.60 Isc14.36 eff22.5% tPmax-0.290 tVoc-0.250 tIsc+0.045 dim1722x1134x30 21.5kg"),
    ("Huawei", "SUN2000-6KTL-M1", "inverter", "Pac6kW Smax6600VA Pdc9kW 2 MPPT MPPT140-980V Vmax1100V Imax/MPPT13.5A eff98.6%"),
    ("Sungrow", "SG33CX", "inverter", "Pac33kW 3 MPPT (6 DC) MPPT200-1000V Vnom585V Vmax1100V Imax/MPPT26A Iscmax/MPPT40A eff98.6%"),
    ("BYD", "Battery-Box HVS", "battery", "LFP 5.12/7.68/10.24/12.8 kWh (2-5 mod da 2.56 kWh) Vnom204.8-512V 25A cont/50A picco"),
    ("Trina", "DE19", "module", "Pmax550/555/560/565W Vmpp42.0/42.2/42.4V Impp13.1A Voc50.0V Isc13.8A"),
]


def parse_seeds() -> list[ParseResult]:
    return [parse_datasheet_text(text, kind, brand, model, "DATI-TERMINALE-MOTORE-DISEGNI.md") for brand, model, kind, text in SEEDS]
