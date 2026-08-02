"""Catalogo simbolico IEC 60617 / CEI EN 60617 per bozze unifilari.

I numeri sono riferimenti di catalogo forniti dal pacchetto Vivergia e restano
marcati VER finche' non vengono riscontrati sul DB ufficiale IEC/CEI.
"""

SYMBOL_CATALOG = {
    "breaker": {"iec": "07-13-05", "status": "OK", "label": "Interruttore automatico"},
    "disconnect": {"iec": "07-13-02", "status": "OK", "label": "Sezionatore"},
    "load_disconnect": {"iec": "07-13-08", "status": "OK", "label": "Sezionatore sotto carico"},
    "fuse": {"iec": "07-21-01", "status": "OK", "label": "Fusibile"},
    "diode": {"iec": "05-03-01", "status": "OK", "label": "Diodo"},
    "transformer": {"iec": "06-09-01/02", "status": "OK", "label": "Trasformatore"},
    "inverter_dcac": {"iec": "06-14-05", "status": "OK", "label": "Convertitore DC/AC"},
    "ground": {"iec": "02-15-01", "status": "OK", "label": "Terra"},
    "rcd": {"iec": "composito", "status": "VER", "label": "Differenziale RCD"},
    "rcbo": {"iec": "composito", "status": "VER", "label": "Magnetotermico-differenziale RCBO"},
    "pi": {"iec": "interruttore/rele'", "status": "VER", "label": "Funzione PI/DDI/SPI"},
    "spd": {"iec": "07-22-xx", "status": "VER", "label": "SPD"},
}

SYMBOL_FOR_TYPE = {
    "interruttore_generale": "breaker",
    "misuratore_scambio": "meter",
    "misuratore_produzione": "meter",
    "protezione_interfaccia": "pi",
    "sezionatore_dc": "disconnect",
    "spd_dc": "spd",
    "inverter": "inverter_dcac",
    "stringa": "diode",
    "terra": "ground",
    "quadro_fv": "rcd",
    "quadro_utenze": "rcd",
}

# Primitives are deliberately line symbols rather than generic component boxes.
SYMBOL_DEFS = """
<defs>
 <symbol id="breaker" viewBox="0 0 50 50"><path d="M5 25h13M32 25h13M18 34V16M32 34V16M18 16L32 34" fill="none" stroke="#111" stroke-width="2"/></symbol>
 <symbol id="disconnect" viewBox="0 0 50 50"><path d="M5 25h15M30 25h15M20 25L31 12" fill="none" stroke="#111" stroke-width="2"/><circle cx="20" cy="25" r="2" fill="#111"/><circle cx="30" cy="25" r="2" fill="#111"/></symbol>
 <symbol id="load_disconnect" viewBox="0 0 50 50"><path d="M5 25h15M30 25h15M20 25L31 12M23 10q10-8 20 0" fill="none" stroke="#111" stroke-width="2"/><circle cx="20" cy="25" r="2" fill="#111"/><circle cx="30" cy="25" r="2" fill="#111"/></symbol>
 <symbol id="fuse" viewBox="0 0 50 50"><path d="M5 25h12M33 25h12M17 18h16v14H17z" fill="white" stroke="#111" stroke-width="2"/><path d="M20 28l4-6 4 6" fill="none" stroke="#111"/></symbol>
 <symbol id="diode" viewBox="0 0 50 50"><path d="M5 25h14M31 25h14M19 16l12 9-12 9zM31 16v18" fill="white" stroke="#111" stroke-width="2"/></symbol>
 <symbol id="transformer" viewBox="0 0 50 50"><path d="M5 25h11M34 25h11M20 10v30M30 10v30M16 14q8 5 0 10t0 10M34 14q-8 5 0 10t0 10" fill="none" stroke="#111" stroke-width="2"/></symbol>
 <symbol id="inverter_dcac" viewBox="0 0 70 50"><path d="M5 25h10M55 25h10M15 8h40v34H15zM22 18h12M22 25h12M22 32h12M42 18q8 7 0 14" fill="white" stroke="#111" stroke-width="2"/><text x="27" y="15" font-size="7" text-anchor="middle">DC</text><text x="45" y="15" font-size="7" text-anchor="middle">AC</text></symbol>
 <symbol id="ground" viewBox="0 0 50 50"><path d="M25 5v20M10 27h30M15 34h20M20 41h10" fill="none" stroke="#111" stroke-width="2"/></symbol>
 <symbol id="spd" viewBox="0 0 50 50"><path d="M25 5v10M12 40l13-25 13 25zM12 40h26" fill="none" stroke="#111" stroke-width="2"/></symbol>
 <symbol id="meter" viewBox="0 0 50 50"><path d="M5 25h8M37 25h8" stroke="#111" stroke-width="2"/><circle cx="25" cy="25" r="12" fill="white" stroke="#111" stroke-width="2"/><text x="25" y="28" text-anchor="middle" font-size="7">kWh</text></symbol>
 <symbol id="rcd" viewBox="0 0 50 50"><path d="M5 25h10M35 25h10M15 34V16M35 34V16M15 16L35 34" fill="none" stroke="#111" stroke-width="2"/><circle cx="25" cy="25" r="9" fill="none" stroke="#111"/></symbol>
 <symbol id="pi" viewBox="0 0 50 50"><path d="M5 25h13M32 25h13M18 34V16M32 34V16M18 16L32 34" fill="none" stroke="#111" stroke-width="2"/><path d="M22 10h12M25 7v6M31 7v6" fill="none" stroke="#111"/></symbol>
</defs>"""


def symbol_note(symbol_id: str) -> str:
    item = SYMBOL_CATALOG.get(symbol_id)
    if not item:
        return ""
    return f"IEC/CEI {item['iec']} · {item['status']}"
