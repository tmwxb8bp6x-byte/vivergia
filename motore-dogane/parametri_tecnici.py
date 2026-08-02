"""Parametri tecnici condivisi tra pratiche e motore accise."""

SOGLIA_OFFICINA_KW = 20.0
SOGLIA_CONFRONTO_DEFAULT = "AC"  # provvisorio: confermare DC-vs-AC col doganalista


def classificazione_soglia(potenza_kw_ac: float, potenza_kwp_dc: float | None = None) -> str:
    ac = float(potenza_kw_ac)
    dc = None if potenza_kwp_dc is None else float(potenza_kwp_dc)
    if ac < SOGLIA_OFFICINA_KW and (dc is None or dc < SOGLIA_OFFICINA_KW):
        return "sotto_soglia_non_dovuta"
    if ac <= SOGLIA_OFFICINA_KW or (dc is not None and dc <= SOGLIA_OFFICINA_KW):
        return "soglia_20kw_borderline"
    return "sopra_soglia"
