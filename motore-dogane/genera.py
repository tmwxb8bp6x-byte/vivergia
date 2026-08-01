"""
Vivergia - Motore Dogane - generazione artefatti.

Due file per la cartella del cliente:
  - XML = file tecnico per l'invio;
  - PDF = copia leggibile che il cliente rivede, conferma e archivia.
"""
from decimal import Decimal, ROUND_HALF_UP
import re
import xml.etree.ElementTree as ET
from textwrap import wrap
from xml.dom import minidom

from modello import Dichiarazione
from calcolo import RisultatoCalcolo
from parametri_fiscali import REGIME_FISCALE_ASSOGGETTATO, REGIME_FISCALE_RINNOVABILI_USO_ESENTE


ADM_NS = "http://energiaelettrica.jaxb.types.controlliEEGN.accise.adm.finanze.it"
ET.register_namespace("", ADM_NS)


def _qname(name: str) -> str:
    return f"{{{ADM_NS}}}{name}"


def _sub(parent: ET.Element, name: str, text) -> ET.Element:
    element = ET.SubElement(parent, _qname(name))
    element.text = "" if text is None else str(text)
    return element


def _money(value) -> str:
    amount = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if amount == 0:
        amount = Decimal("0.00")
    return str(amount)


def _int_kwh(value) -> str:
    return str(int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))


def _decimal_8_4(value) -> str:
    return str(Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def _decimal_7_2(value) -> str:
    return str(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _aliquota_eur_kwh(value_eur_mwh) -> str:
    value = Decimal(str(value_eur_mwh)) / Decimal("1000")
    return str(value.quantize(Decimal("0.0000001"), rounding=ROUND_HALF_UP))


def _sanitized(value: str, pattern: str, fallback: str, max_len: int = None) -> str:
    value = re.sub(r"[^A-Za-z0-9.,\-/]", "", value or "")
    if max_len is not None:
        value = value[:max_len]
    return value if re.fullmatch(pattern, value or "") else fallback


def _codice_ditta(d: Dichiarazione) -> str:
    return _sanitized(d.titolare.codice_ditta.upper(), r"[A-Z]{3}[0-9]{5}[A-Z]", "AAA00000A")


def _matricola(d: Dichiarazione, tipo: str, fallback: str) -> str:
    for contatore in d.contatori:
        if contatore.tipo.upper() == tipo or contatore.tipo.lower() == tipo.lower():
            return _sanitized(contatore.matricola, r"[A-Za-z0-9.,\-/]{1,15}", fallback, max_len=15)
    return fallback


def _pod(d: Dichiarazione) -> str:
    return _sanitized(d.impianto.pod, r"[A-Za-z0-9]{1,20}", "PODFITTIZIO0001", max_len=20)


def _add_contatori_type(parent: ET.Element, matr: str, kwh: float) -> None:
    contatore = ET.SubElement(parent, _qname("Contatore"))
    _sub(contatore, "Matr", matr)
    _sub(contatore, "Kwh", _int_kwh(kwh))
    _sub(contatore, "LettA", "0")
    _sub(contatore, "LettP", _int_kwh(kwh))
    _sub(contatore, "DiffLett", _decimal_8_4(kwh))
    _sub(contatore, "CostLett", _decimal_7_2("1"))
    _sub(parent, "Totale", _int_kwh(kwh))


def _add_g(parent: ET.Element, d: Dichiarazione) -> None:
    contatore = ET.SubElement(parent, _qname("Contatore"))
    immessa = d.tot_immessa
    _sub(contatore, "Matr", _matricola(d, "M2", "M2FITTIZIO"))
    _sub(contatore, "Tipo", "A")
    _sub(contatore, "Id", _pod(d))
    _sub(contatore, "Kwh", _int_kwh(immessa))
    _sub(contatore, "LettA", "0")
    _sub(contatore, "LettP", _int_kwh(immessa))
    _sub(contatore, "DiffLett", _decimal_8_4(immessa))
    _sub(contatore, "CostLett", _decimal_7_2("1"))
    _sub(contatore, "CodCat", "L219")
    _sub(parent, "Totale", _int_kwh(immessa))


def _add_g_per_differenza(parent: ET.Element, d: Dichiarazione) -> None:
    contatore = ET.SubElement(parent, _qname("Contatore"))
    immessa = d.tot_immessa
    _sub(contatore, "Matr", "")
    _sub(contatore, "Tipo", "A")
    _sub(contatore, "Id", _pod(d))
    _sub(contatore, "Kwh", _int_kwh(immessa))
    _sub(contatore, "LettA", "")
    _sub(contatore, "LettP", "")
    _sub(contatore, "DiffLett", "")
    _sub(contatore, "CostLett", "")
    _sub(contatore, "CodCat", "L219")
    _sub(parent, "Totale", _int_kwh(immessa))


def _add_m(parent: ET.Element, r: RisultatoCalcolo) -> None:
    _sub(parent, "Prov", "TO")
    _sub(parent, "CodCat", "L219")
    _sub(parent, "Mese", "0")
    consumi = ET.SubElement(parent, _qname("Consumi"))
    _sub(consumi, "Progr", "1")
    _sub(consumi, "QtaUP", "0")
    _sub(consumi, "NumUt", "1")
    _sub(consumi, "QtaUC", _int_kwh(r.quota_assoggettata_kwh))


def _add_p(parent: ET.Element, r: RisultatoCalcolo) -> None:
    _sub(parent, "Prov", "TO")
    _sub(parent, "Mese", "0")
    _sub(parent, "Cap", "1411")
    _sub(parent, "Art", "01")
    liquid = ET.SubElement(parent, _qname("Liquid"))
    _sub(liquid, "Progr", "1")
    _sub(liquid, "TipoR", "0")
    dettaglio = ET.SubElement(liquid, _qname("Dettaglio"))
    _sub(dettaglio, "Qta", _int_kwh(r.quota_assoggettata_kwh))
    _sub(dettaglio, "Aliq", _aliquota_eur_kwh(r.aliquota_eur_mwh))
    _sub(liquid, "Totale", _money(r.accisa_dovuta_eur))


def _add_q(parent: ET.Element, r: RisultatoCalcolo) -> None:
    _sub(parent, "Ambito", "TO")
    _sub(parent, "Cap", "1411")
    _sub(parent, "Art", "01")
    values = [
        ("1", r.accisa_dovuta_eur),
        ("2", r.diritto_licenza_eur),
        ("3", -Decimal(str(r.acconti_versati_eur))),
        ("4", r.saldo_eur),
    ]
    for progr, amount in values:
        riep = ET.SubElement(parent, _qname("RiepSaldo"))
        _sub(riep, "Progr", progr)
        _sub(riep, "Imp", _money(amount))


def _write_pretty(root: ET.Element, path: str) -> str:
    ET.register_namespace("", ADM_NS)
    grezzo = ET.tostring(root, encoding="utf-8")
    pretty = minidom.parseString(grezzo).toprettyxml(indent="  ", encoding="utf-8")
    with open(path, "wb") as f:
        f.write(pretty)
    return path


def genera_xml_adm_annuale(d: Dichiarazione, r: RisultatoCalcolo, path: str) -> str:
    """Genera XML annuale nel tracciato ADM EnergiaElettrica_2021.xsd."""
    root = ET.Element(_qname("EnergiaElettrica"))
    root.append(ET.Comment("Vivergia: XML annuale ADM generato da dati seed/API. Identificativi fittizi dove indicato nei dati sorgente."))

    dich = ET.SubElement(root, _qname("Dich"))
    _sub(dich, "CodDitta", _codice_ditta(d))
    _sub(dich, "TipoSogg", "L")
    _sub(dich, "CodAtt", "01" if r.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE else "02")
    _sub(dich, "ComUffAmm", "Torino")
    _sub(dich, "ProvUffAmm", "TO")
    _sub(dich, "IndUffAmm", "Via Fittizia 1")
    _sub(root, "Anno", d.anno)

    root.append(ET.Comment("Quadro A: produzione totale da contatore produzione."))
    quadro_a = ET.SubElement(root, _qname("A"))
    _add_contatori_type(quadro_a, _matricola(d, "M1", "M1FITTIZIO"), d.tot_prodotta)

    root.append(ET.Comment("Quadro G: energia ceduta/immessa in rete."))
    quadro_g = ET.SubElement(root, _qname("G"))
    if r.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE:
        _add_g_per_differenza(quadro_g, d)
    else:
        _add_g(quadro_g, d)

    if r.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE:
        root.append(ET.Comment("Regime rinnovabili uso esente: autoconsumo calcolato per differenza produzione-ceduta; quadro L non richiesto; nessun M/P con imposta."))
        return _write_pretty(root, path)

    root.append(ET.Comment("Quadro M: consumi assoggettati ad accisa."))
    quadro_m = ET.SubElement(root, _qname("M"))
    _add_m(quadro_m, r)

    root.append(ET.Comment("Quadro P: liquidazione accisa, aliquota espressa in euro/kWh come richiesto dal tracciato."))
    quadro_p = ET.SubElement(root, _qname("P"))
    _add_p(quadro_p, r)

    root.append(ET.Comment("Quadro Q: riepilogo saldo accisa per ambito."))
    quadro_q = ET.SubElement(root, _qname("Q"))
    _add_q(quadro_q, r)

    return _write_pretty(root, path)


SEMESTRALE_2026_SCHEMA_PROVVISORIO = "semestrale_2026_modello_officine_PROVVISORIO"


def _plain_sub(parent: ET.Element, name: str, text=None, attrs=None) -> ET.Element:
    element = ET.SubElement(parent, name, attrs or {})
    element.text = "" if text is None else str(text)
    return element


def _semestre_meta(d: Dichiarazione) -> dict:
    if d.periodo == "SEM1":
        return {"semestre": "1", "dal": f"{d.anno}-01-01", "al": f"{d.anno}-06-30"}
    if d.periodo == "SEM2":
        return {"semestre": "2", "dal": f"{d.anno}-07-01", "al": f"{d.anno}-12-31"}
    return {"semestre": "", "dal": f"{d.anno}-01-01", "al": f"{d.anno}-12-31"}


def _add_frontespizio_semestrale(parent: ET.Element, d: Dichiarazione, r: RisultatoCalcolo) -> None:
    meta = _semestre_meta(d)
    front = ET.SubElement(parent, "Frontespizio")
    _plain_sub(front, "TipoDichiarazione", "dichiarazione_semestrale_consumo_energia_elettrica")
    periodo = ET.SubElement(front, "Periodo")
    _plain_sub(periodo, "Anno", d.anno)
    _plain_sub(periodo, "Semestre", meta["semestre"])
    _plain_sub(periodo, "Dal", meta["dal"])
    _plain_sub(periodo, "Al", meta["al"])

    tit = ET.SubElement(front, "Titolare")
    _plain_sub(tit, "CodiceDitta", d.titolare.codice_ditta)
    _plain_sub(tit, "RagioneSociale", d.titolare.ragione_sociale)
    _plain_sub(tit, "PartitaIVA", d.titolare.partita_iva)
    _plain_sub(tit, "CodiceFiscale", d.titolare.codice_fiscale)
    _plain_sub(tit, "UfficioADM", d.titolare.ufficio_adm)

    imp = ET.SubElement(front, "Impianto")
    _plain_sub(imp, "PotenzaKW", f"{d.impianto.potenza_kw:.2f}")
    _plain_sub(imp, "POD", d.impianto.pod)
    _plain_sub(imp, "Ubicazione", d.impianto.ubicazione)
    _plain_sub(imp, "DataAttivazione", d.impianto.data_attivazione)
    _plain_sub(imp, "TipoFonte", d.impianto.fonte)
    _plain_sub(imp, "RegimeOperativo", d.impianto.regime)
    _plain_sub(imp, "RegimeFiscale", r.regime_fiscale)


def _add_riga_mensile_semestrale(
    parent: ET.Element,
    mese,
    kwh,
    matricola: str = "",
    origine: str = "quantitativo_kwh_disponibile",
) -> None:
    row = ET.SubElement(parent, "RigaMensile", {"mese": str(mese.mese)})
    _plain_sub(row, "Mese", mese.nome_mese, {"numero": str(mese.mese)})
    _plain_sub(row, "MatricolaContatore", matricola)
    _plain_sub(row, "LetturaFinale", "")
    _plain_sub(row, "LetturaIniziale", "")
    _plain_sub(row, "Differenza", "")
    _plain_sub(row, "CostanteLettura", "")
    _plain_sub(row, "Chilowattora", _int_kwh(kwh))
    _plain_sub(row, "TotaleMeseKWh", _int_kwh(kwh))
    _plain_sub(row, "OrigineDato", origine)


def _add_quadro_a_semestrale(parent: ET.Element, d: Dichiarazione) -> None:
    quadro = ET.SubElement(parent, "QuadroA", {"descrizione": "PRODUZIONE"})
    _plain_sub(quadro, "NotaCompilazione", "Struttura mensile del modello officine semestrale 2026.")
    matricola = _matricola(d, "M1", "")
    for mese in sorted(d.mesi, key=lambda item: item.mese):
        _add_riga_mensile_semestrale(quadro, mese, mese.prodotta_kwh, matricola)
    _plain_sub(quadro, "TotaleQuadroAKWh", _int_kwh(d.tot_prodotta))


def _add_quadro_g_semestrale(parent: ET.Element, d: Dichiarazione) -> None:
    quadro = ET.SubElement(parent, "QuadroG", {"descrizione": "ENERGIA ELETTRICA CEDUTA"})
    _plain_sub(quadro, "NotaCompilazione", "Energia ceduta/immessa; tipologia cessione da confermare nel tracciato ADM 2026.")
    matricola = _matricola(d, "M2", "")
    for mese in sorted(d.mesi, key=lambda item: item.mese):
        row = ET.SubElement(quadro, "RigaMensile", {"mese": str(mese.mese)})
        _plain_sub(row, "Mese", mese.nome_mese, {"numero": str(mese.mese)})
        _plain_sub(
            row,
            "TipologiaCessione",
            "energia_ceduta_alla_rete_da_confermare",
            {"codice_adm": "DA_CONFERMARE", "provvisorio": "true"},
        )
        _plain_sub(row, "CodiceIdentificativo", _pod(d))
        _plain_sub(row, "MatricolaContatore", matricola)
        _plain_sub(row, "LetturaFinale", "")
        _plain_sub(row, "LetturaIniziale", "")
        _plain_sub(row, "Differenza", "")
        _plain_sub(row, "CostanteLettura", "")
        _plain_sub(row, "Chilowattora", _int_kwh(mese.immessa_kwh))
        _plain_sub(row, "TotaleMeseKWh", _int_kwh(mese.immessa_kwh))
        _plain_sub(row, "OrigineDato", "energia_ceduta_disponibile_da_letture_o_api")
    _plain_sub(quadro, "TotaleQuadroGKWh", _int_kwh(d.tot_immessa))


def _add_autoconsumo_fv_esente(parent: ET.Element, d: Dichiarazione, r: RisultatoCalcolo) -> None:
    blocco = ET.SubElement(parent, "AutoconsumoUsoProprioEsente", {"metodo": "produzione_meno_energia_ceduta"})
    _plain_sub(
        blocco,
        "NotaMetodo",
        "Autoconsumo determinato per differenza; campi matricola/letture non richiesti per questo calcolo secondo chiarimenti ADM 20/2026.",
    )
    for mese in sorted(d.mesi, key=lambda item: item.mese):
        row = ET.SubElement(blocco, "RigaMensile", {"mese": str(mese.mese)})
        _plain_sub(row, "Mese", mese.nome_mese, {"numero": str(mese.mese)})
        _plain_sub(row, "ProdottaKWh", _int_kwh(mese.prodotta_kwh))
        _plain_sub(row, "CedutaKWh", _int_kwh(mese.immessa_kwh))
        _plain_sub(row, "AutoconsumoKWh", _int_kwh(mese.autoconsumo_kwh))
    _plain_sub(blocco, "TotaleAutoconsumoKWh", _int_kwh(r.tot_autoconsumo_kwh))


def _add_quadri_assoggettato_provvisori(parent: ET.Element, r: RisultatoCalcolo) -> None:
    liquidazione = ET.SubElement(parent, "QuadriLiquidazioneProvvisori", {"regime": REGIME_FISCALE_ASSOGGETTATO})
    for nome, dati in r.quadri.items():
        if nome in {"A_produzione", "G_energia_ceduta_rete"}:
            continue
        q = ET.SubElement(liquidazione, "QuadroProvvisorio", {"id": nome})
        for k, v in dati.items():
            _plain_sub(q, "Voce", v, {"nome": str(k)})


def genera_xml_semestrale_provvisorio(d: Dichiarazione, r: RisultatoCalcolo, path: str) -> str:
    """Genera XML semestrale 2026 provvisorio secondo il modello officine ADM."""
    root = ET.Element("DichiarazioneSemestraleEnergiaElettricaProvvisoria", {
        "anno": str(d.anno),
        "periodo": d.periodo,
        "schema": SEMESTRALE_2026_SCHEMA_PROVVISORIO,
        "validazione_xsd": "NON_ESEGUITA_XSD_2026_NON_PUBBLICO",
        "fonte_modello": "backend/riferimenti-adm/semestrale_2026_modello_officine.pdf",
        "fonte_istruzioni": "backend/riferimenti-adm/semestrale_2026_istruzioni_officine.pdf",
        "fonte_chiarimenti": "backend/riferimenti-adm/chiarimenti_semestrale_2026_20.pdf",
    })

    _plain_sub(root, "Avvertenza", "PROVVISORIO: nessun XSD ADM 2026 pubblico; struttura derivata dai riferimenti locali semestrale_2026_*.")
    _add_frontespizio_semestrale(root, d, r)
    _add_quadro_a_semestrale(root, d)
    _add_quadro_g_semestrale(root, d)

    if r.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE:
        _add_autoconsumo_fv_esente(root, d, r)
    else:
        _add_quadri_assoggettato_provvisori(root, r)

    riepilogo = ET.SubElement(root, "RiepilogoRegime")
    _plain_sub(riepilogo, "RegimeFiscale", r.regime_fiscale)
    _plain_sub(riepilogo, "ProduzioneKWh", _int_kwh(r.tot_prodotta_kwh))
    _plain_sub(riepilogo, "CedutaKWh", _int_kwh(r.tot_immessa_kwh))
    _plain_sub(riepilogo, "AutoconsumoKWh", _int_kwh(r.tot_autoconsumo_kwh))
    _plain_sub(riepilogo, "AccisaDovutaEUR", _money(r.accisa_dovuta_eur))

    if r.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE:
        _plain_sub(riepilogo, "LNonRichiesto", "true")
        _plain_sub(riepilogo, "ImpostaNonCompilata", "true")
        _plain_sub(riepilogo, "Nota", "FV rinnovabili uso proprio esente: solo quadri A e G pertinenti, accisa 0.")
    else:
        _plain_sub(riepilogo, "LNonRichiesto", "false")
        _plain_sub(riepilogo, "Nota", "Regime assoggettato mantenuto come percorso provvisorio fino a tracciato 2026 definitivo.")

    return _write_pretty(root, path)


def genera_xml(d: Dichiarazione, r: RisultatoCalcolo, path: str) -> str:
    if d.periodo == "ANNO":
        return genera_xml_adm_annuale(d, r, path)
    return genera_xml_semestrale_provvisorio(d, r, path)


def _html_dichiarazione(d: Dichiarazione, r: RisultatoCalcolo) -> str:
    righe = "".join(
        f"<tr><td>{m.nome_mese}</td><td class='n'>{m.prodotta_kwh:,.0f}</td>"
        f"<td class='n'>{m.immessa_kwh:,.0f}</td><td class='n'>{m.autoconsumo_kwh:,.0f}</td></tr>"
        for m in d.mesi
    )
    regime_label = "Rinnovabili uso esente" if r.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE else "Assoggettato"
    diritto_label = "Diritto licenza (DA VERIFICARE)" if r.diritto_licenza_eur else "Diritto licenza non inserito come dovuto"
    liquidazione = (
        f"Autoconsumo assoggettato: <b>{r.quota_assoggettata_kwh:,.0f} kWh</b> · "
        f"aliquota <b>€{r.aliquota_eur_mwh:.2f}/MWh</b> → accisa dovuta <b>€{r.accisa_dovuta_eur:,.2f}</b><br>"
        f"{diritto_label}: <b>€{r.diritto_licenza_eur:.2f}</b>"
    )
    if r.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE:
        liquidazione = (
            f"Regime fiscale: <b>{regime_label}</b><br>"
            f"Autoconsumo per differenza prodotta-ceduta: <b>{r.tot_autoconsumo_kwh:,.0f} kWh</b><br>"
            f"Accisa dovuta: <b>€{r.accisa_dovuta_eur:,.2f}</b><br>"
            f"{diritto_label}: <b>€{r.diritto_licenza_eur:.2f}</b>"
        )
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><style>
@page{{size:A4;margin:16mm}}
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;color:#16241d;font-size:10pt}}
h1{{font-size:17pt;color:#0E5137;margin:0 0 2px}}
h2{{font-size:11.5pt;color:#0E5137;border-bottom:2px solid #2FBF71;padding-bottom:3px;margin:14px 0 6px}}
.small{{color:#5f6f67;font-size:8.5pt}}
table{{width:100%;border-collapse:collapse;font-size:9pt;margin:4px 0}}
th{{background:#0E5137;color:#fff;text-align:left;padding:4px 6px}}
td{{padding:4px 6px;border-bottom:1px solid #e3ebe7}}
td.n,th.n{{text-align:right}}
tr:nth-child(even) td{{background:#f5f9f7}}
.box{{background:#eaf5ee;border-left:4px solid #2FBF71;padding:8px 11px;border-radius:0 6px 6px 0;margin:6px 0}}
.warn{{background:#fbf0e9;border-left-color:#E8A93A;font-size:8.5pt}}
.grid{{display:flex;gap:14px}}.grid>div{{flex:1}}
</style></head><body>
<h1>Dichiarazione annuale di consumo — Energia elettrica</h1>
<div class="small">Officina elettrica · anno d'imposta {d.anno} · periodo {d.periodo} · bozza generata da Vivergia (copia da rivedere e confermare)</div>
<div class="grid">
<div><h2>Titolare</h2>{d.titolare.ragione_sociale}<br>P.IVA {d.titolare.partita_iva}<br>
Codice ditta {d.titolare.codice_ditta}<br>{d.titolare.ufficio_adm}</div>
<div><h2>Impianto</h2>{d.impianto.potenza_kw:.0f} kW · {d.impianto.regime}<br>POD {d.impianto.pod}<br>
{d.impianto.ubicazione}<br>Regime fiscale: {regime_label}<br>Attivo dal {d.impianto.data_attivazione}</div>
</div>
<h2>Energia (kWh)</h2>
<table><tr><th>Mese</th><th class="n">Prodotta</th><th class="n">Immessa in rete</th><th class="n">Autoconsumo</th></tr>
{righe}
<tr style="font-weight:700"><td>Totale {d.anno}</td><td class="n">{r.tot_prodotta_kwh:,.0f}</td>
<td class="n">{r.tot_immessa_kwh:,.0f}</td><td class="n">{r.tot_autoconsumo_kwh:,.0f}</td></tr>
</table>
<h2>Liquidazione</h2>
<div class="box">{liquidazione}</div>
<div class="box">Acconti versati: <b>€{r.acconti_versati_eur:,.2f}</b> ·
saldo: <b>€{r.saldo_eur:,.2f}</b></div>
<div class="box warn"><b>Nota.</b> {r.nota_parametri} Questa e' una bozza
di lavoro: il cliente rivede, conferma e invia con il proprio SPID.</div>
</body></html>"""


def genera_pdf(d: Dichiarazione, r: RisultatoCalcolo, path: str) -> str:
    """Genera il PDF leggibile via weasyprint."""
    try:
        from weasyprint import HTML
        HTML(string=_html_dichiarazione(d, r)).write_pdf(path)
    except Exception:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        c = canvas.Canvas(path, pagesize=A4)
        width, height = A4
        y = height - 48
        lines = [
            "Vivergia - Dichiarazione consumo energia elettrica",
            f"Anno imposta: {d.anno} - Periodo: {d.periodo}",
            f"Titolare: {d.titolare.ragione_sociale}",
            f"P.IVA/CF: {d.titolare.partita_iva} / {d.titolare.codice_fiscale}",
            f"Codice ditta ADM: {d.titolare.codice_ditta}",
            f"Impianto: {d.impianto.potenza_kw:.2f} kW - POD {d.impianto.pod}",
            f"Regime fiscale: {r.regime_fiscale}",
            f"Prodotta: {r.tot_prodotta_kwh:.2f} kWh",
            f"Immessa: {r.tot_immessa_kwh:.2f} kWh",
            f"Autoconsumo: {r.tot_autoconsumo_kwh:.2f} kWh",
            f"Accisa dovuta: EUR {r.accisa_dovuta_eur:.2f}",
            f"Diritto licenza: EUR {r.diritto_licenza_eur:.2f} ({r.diritto_licenza_stato})",
            f"Acconti: EUR {r.acconti_versati_eur:.2f}",
            f"Saldo: EUR {r.saldo_eur:.2f}",
            "",
            r.nota_parametri,
            "Bozza di lavoro: il cliente rivede, conferma e invia con il proprio SPID.",
        ]
        c.setFont("Helvetica-Bold", 14)
        c.drawString(48, y, lines[0])
        y -= 28
        c.setFont("Helvetica", 10)
        for line in lines[1:]:
            wrapped = wrap(line, width=90) if line else [""]
            for part in wrapped:
                if y < 48:
                    c.showPage()
                    c.setFont("Helvetica", 10)
                    y = height - 48
                c.drawString(48, y, part)
                y -= 16
        c.showPage()
        c.save()
    return path
