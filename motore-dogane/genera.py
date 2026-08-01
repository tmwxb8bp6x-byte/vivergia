"""
Vivergia — Motore Dogane · GENERAZIONE ARTEFATTI
Due file per la cartella del cliente:
  - XML  = il file tecnico per l'invio (struttura tracciato ADM; da allineare
           all'XSD ufficiale EnergiaElettrica.xsd quando lo abbiamo dal doganalista)
  - PDF  = la copia leggibile che il cliente rivede, conferma e archivia
"""
import xml.etree.ElementTree as ET
from textwrap import wrap
from xml.dom import minidom

from modello import Dichiarazione
from calcolo import RisultatoCalcolo


def genera_xml(d: Dichiarazione, r: RisultatoCalcolo, path: str) -> str:
    """Genera l'XML della dichiarazione. STRUTTURA PROVVISORIA da allineare all'XSD ADM."""
    root = ET.Element("DichiarazioneConsumoEE", {
        "anno": str(d.anno),
        "periodo": d.periodo,
        "schema": "bozza-vivergia-0.2",   # <-- sostituire con EnergiaElettrica.xsd ADM
    })

    tit = ET.SubElement(root, "Titolare")
    ET.SubElement(tit, "CodiceDitta").text = d.titolare.codice_ditta
    ET.SubElement(tit, "RagioneSociale").text = d.titolare.ragione_sociale
    ET.SubElement(tit, "PartitaIVA").text = d.titolare.partita_iva
    ET.SubElement(tit, "CodiceFiscale").text = d.titolare.codice_fiscale
    ET.SubElement(tit, "UfficioADM").text = d.titolare.ufficio_adm

    imp = ET.SubElement(root, "Impianto")
    ET.SubElement(imp, "PotenzaKW").text = f"{d.impianto.potenza_kw:.2f}"
    ET.SubElement(imp, "POD").text = d.impianto.pod
    ET.SubElement(imp, "Ubicazione").text = d.impianto.ubicazione
    ET.SubElement(imp, "DataAttivazione").text = d.impianto.data_attivazione
    ET.SubElement(imp, "Regime").text = d.impianto.regime

    cont = ET.SubElement(root, "Contatori")
    for c in d.contatori:
        ET.SubElement(cont, "Contatore", {"tipo": c.tipo, "matricola": c.matricola})

    quadri = ET.SubElement(root, "Quadri")
    for nome, dati in r.quadri.items():
        q = ET.SubElement(quadri, "Quadro", {"id": nome})
        for k, v in dati.items():
            ET.SubElement(q, "Voce", {"nome": str(k)}).text = f"{v}"

    grezzo = ET.tostring(root, encoding="utf-8")
    pretty = minidom.parseString(grezzo).toprettyxml(indent="  ", encoding="utf-8")
    with open(path, "wb") as f:
        f.write(pretty)
    return path


def _html_dichiarazione(d: Dichiarazione, r: RisultatoCalcolo) -> str:
    righe = "".join(
        f"<tr><td>{m.nome_mese}</td><td class='n'>{m.prodotta_kwh:,.0f}</td>"
        f"<td class='n'>{m.immessa_kwh:,.0f}</td><td class='n'>{m.autoconsumo_kwh:,.0f}</td></tr>"
        for m in d.mesi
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
{d.impianto.ubicazione}<br>Attivo dal {d.impianto.data_attivazione}</div>
</div>
<h2>Energia (kWh)</h2>
<table><tr><th>Mese</th><th class="n">Prodotta</th><th class="n">Immessa in rete</th><th class="n">Autoconsumo</th></tr>
{righe}
<tr style="font-weight:700"><td>Totale {d.anno}</td><td class="n">{r.tot_prodotta_kwh:,.0f}</td>
<td class="n">{r.tot_immessa_kwh:,.0f}</td><td class="n">{r.tot_autoconsumo_kwh:,.0f}</td></tr>
</table>
<h2>Liquidazione</h2>
<div class="box">Autoconsumo assoggettato: <b>{r.quota_assoggettata_kwh:,.0f} kWh</b> ·
aliquota <b>€{r.aliquota_eur_mwh:.2f}/MWh</b> → accisa dovuta <b>€{r.accisa_dovuta_eur:,.2f}</b><br>
Diritto di licenza annuale: <b>€{r.diritto_licenza_eur:.2f}</b></div>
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
            f"Prodotta: {r.tot_prodotta_kwh:.2f} kWh",
            f"Immessa: {r.tot_immessa_kwh:.2f} kWh",
            f"Autoconsumo: {r.tot_autoconsumo_kwh:.2f} kWh",
            f"Accisa dovuta: EUR {r.accisa_dovuta_eur:.2f}",
            f"Diritto licenza: EUR {r.diritto_licenza_eur:.2f}",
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
