"""D8: assemblatore del fascicolo editabile per una commessa.

Il modulo produce un pacchetto locale per il perito. I dati mancanti restano
espliciti come ``DA COMPLETARE`` e nessun file contiene una firma software.
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import zipfile
from html import escape
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from .layout_moduli import build_layout, export_pdf as export_layout_pdf, layout_to_svg, roof_segments_from_osm
from .modello_3d import build_d7_outputs
from .planimetria_elettrica import export_pdf as export_planimetria_pdf, planimetria_elettrica_svg
from .unifilare_generatore import build_graph, export_dwg, export_pdf as export_unifilare_pdf, graph_to_svg
from .schemi_quadri import build_quadri_graph, export_pdf as export_quadri_pdf, quadri_to_svg
from strutturale.motore import calculate_structural_case, export_pdf as export_structural_pdf, report_svg


STATO = "bozza DA VALIDARE PERITO - il software non firma"

DOSSENA = {
    "id": "dossena",
    "committente": "Dossena Giovanna",
    "ubicazione": "Via Gameragna 45, Celle Ligure (SV)",
    "potenza_kwp": 7.44,
    "potenza_kw_ac": 6.0,
    "moduli": "26 x 270 Wp + 6 x 70 Wp",
    "inverter": "1 x 3300 Wp + 2 x 3000 Wp",
    "connessione": "BT trifase",
    "pitch": 30.0,
    "azimuth": 180.0,
}

SLOTS = {
    "DG_In_A": 16, "FV_protezione_stringa_A": 10,
    "DC_cavo_tipo": "H1Z2Z2-K", "DC_cavo_sezione_mm2": 4,
    "DC_sezionatore_A": 16, "DC_sezionatore_V": 690, "DC_fusibile_A": None,
    "AC_FV_differenziale_Idn_mA": 300, "AC_FV_differenziale_tipo": "A",
    "AC_utenze_differenziale_Idn_mA": 30, "AC_utenze_differenziale_tipo": "A",
    "SPI_DDI": "ABB CM-UFD.M22",
}

CALCOLI = {
    "stringhe": [
        {"id": "S1", "moduli": 8, "potenza_wp": 2160, "sezione_mm2": 4},
        {"id": "S2", "moduli": 10, "potenza_wp": 2700, "sezione_mm2": 4},
        {"id": "S3", "moduli": 14, "potenza_wp": 2580, "sezione_mm2": 4},
    ],
    "uscite_inverter": [
        {"id": "INV1", "potenza_w": 3300, "cavo_tipo": "FG7(O)R", "sezione_mm2": 2.5},
        {"id": "INV2", "potenza_w": 3000, "cavo_tipo": "FG7(O)R", "sezione_mm2": 2.5},
        {"id": "INV3", "potenza_w": 3000, "cavo_tipo": "FG7(O)R", "sezione_mm2": 2.5},
    ],
}


def _xml_file(path: Path, content: str, files: dict[str, str]) -> None:
    files[str(path)] = content


def _docx_xml(title: str, paragraphs: list[str]) -> dict[str, bytes]:
    body = [f'<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr><w:r><w:t>{escape(title)}</w:t></w:r></w:p>']
    for text in paragraphs:
        body.append(f'<w:p><w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>')
    body.append('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1200" w:right="1200" w:bottom="1200" w:left="1200"/></w:sectPr>')
    document = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + ''.join(body) + '</w:body></w:document>'
    return {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/document.xml": document,
        "word/_rels/document.xml.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>',
    }


def write_docx(path: Path, title: str, paragraphs: list[str]) -> None:
    files = _docx_xml(title, paragraphs)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)


def write_xlsx(path: Path, title: str, rows: list[list[Any]]) -> None:
    def cell(value: Any, ref: str) -> str:
        text = escape(str(value))
        return f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>'
    sheet_rows = []
    for r_index, row in enumerate(rows, 1):
        sheet_rows.append(f'<row r="{r_index}">' + ''.join(cell(value, f"{chr(65 + c)}{r_index}") for c, value in enumerate(row)) + '</row>')
    files = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": f'<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><fileVersion appName="Vivergia"/><sheets><sheet name="{escape(title)}" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        "xl/worksheets/sheet1.xml": f'<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{"".join(sheet_rows)}</sheetData></worksheet>',
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)


def svg_to_dxf(svg_path: Path, dxf_path: Path, title: str) -> None:
    import ezdxf
    root = ET.parse(svg_path).getroot()
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_text(f"{title} · {STATO.upper()}", dxfattribs={"height": 4}).set_placement((0, 0))
    for element in root.iter():
        tag = element.tag.rsplit("}", 1)[-1]
        if tag == "line":
            try:
                msp.add_line((float(element.attrib["x1"]), -float(element.attrib["y1"])), (float(element.attrib["x2"]), -float(element.attrib["y2"])))
            except (KeyError, ValueError):
                continue
        elif tag in {"rect", "polygon"}:
            if tag == "rect":
                try:
                    x, y, w, h = (float(element.attrib.get(key, 0)) for key in ("x", "y", "width", "height"))
                    points = [(x, -y), (x + w, -y), (x + w, -(y + h)), (x, -(y + h))]
                except ValueError:
                    continue
            else:
                points = []
                for pair in re.findall(r"(-?[\d.]+),(-?[\d.]+)", element.attrib.get("points", "")):
                    points.append((float(pair[0]), -float(pair[1])))
            if len(points) >= 3:
                msp.add_lwpolyline(points, close=True)
        elif tag == "text" and (element.text or "").strip():
            try:
                msp.add_text((element.text or "").strip(), dxfattribs={"height": 2}).set_placement((float(element.attrib.get("x", 0)), -float(element.attrib.get("y", 0))))
            except ValueError:
                pass
    doc.saveas(dxf_path)


def _write_report_pdf(path: Path, title: str, rows: list[tuple[str, str]]) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen.canvas import Canvas
    canvas = Canvas(str(path), pagesize=A4)
    width, height = A4
    canvas.setFont("Helvetica-Bold", 16); canvas.drawString(36, height - 48, title)
    canvas.setFont("Helvetica", 9); canvas.drawString(36, height - 68, STATO)
    y = height - 105
    for label, value in rows:
        if y < 45:
            canvas.showPage(); y = height - 45
        canvas.setFont("Helvetica-Bold", 9); canvas.drawString(42, y, str(label)[:36])
        canvas.setFont("Helvetica", 9); canvas.drawString(170, y, str(value)[:100]); y -= 18
    canvas.setFont("Helvetica-Oblique", 8); canvas.drawString(36, 25, "Il software non firma. Validazione e firma restano del professionista.")
    canvas.save()


def _pngs_to_pdf(paths: list[Path], output: Path) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen.canvas import Canvas
    canvas = Canvas(str(output), pagesize=A4)
    width, height = A4
    for path in paths:
        canvas.setFont("Helvetica-Bold", 12); canvas.drawString(36, height - 42, f"D7 · {path.stem}")
        image = ImageReader(str(path)); iw, ih = image.getSize(); scale = min((width - 72) / iw, (height - 90) / ih)
        canvas.drawImage(image, 36, 48, iw * scale, ih * scale, preserveAspectRatio=True)
        canvas.showPage()
    canvas.save()


def _preview_index(path: Path, entries: list[dict[str, Any]]) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen.canvas import Canvas
    canvas = Canvas(str(path), pagesize=A4); width, height = A4
    canvas.setFont("Helvetica-Bold", 20); canvas.drawString(42, height - 52, "VIVERGIA · FASCICOLO TECNICO")
    canvas.setFont("Helvetica", 11); canvas.drawString(42, height - 72, f"Dossena · {STATO}")
    y = height - 115
    for index, entry in enumerate(entries, 1):
        if y < 50:
            canvas.showPage(); y = height - 50
        canvas.setFont("Helvetica-Bold", 10); canvas.drawString(48, y, f"{index:02d}  {entry['codice']} · {entry['titolo']}")
        canvas.setFont("Helvetica", 8); canvas.drawString(70, y - 13, f"{entry['formato']} · {entry['stato']}"); y -= 32
    canvas.setFont("Helvetica-Oblique", 8); canvas.drawString(42, 28, "Anteprima: verificare ogni elaborato prima del deposito.")
    canvas.save()


def _make_layout() -> dict[str, Any]:
    segment = {"id": "DOSSENA-FALDA-1", "pitch_degrees": DOSSENA["pitch"], "azimuth_degrees": DOSSENA["azimuth"], "area_m2": 112, "polygon_m": [[0, 0], [14, 0], [14, 8], [0, 8]], "source_status": "VER"}
    return build_layout({"id": "dossena", "n_moduli": 32, "setback_m": 0.5}, [segment], {"length_mm": 1722, "width_mm": 1134}, source="D8 · falda sintetica da validare")


def build_fascicolo(output_dir: str | Path) -> dict[str, Any]:
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    editable = out / "editabili"; pdfs = out / "pdf-elaborati"; editable.mkdir(exist_ok=True); pdfs.mkdir(exist_ok=True)
    layout = _make_layout()
    layout_svg = layout_to_svg(layout); layout_svg_path = pdfs / "D4-layout-moduli.svg"; layout_svg_path.write_text(layout_svg, encoding="utf-8"); export_layout_pdf(layout_svg, pdfs / "D4-layout-moduli.pdf")
    plan_svg = planimetria_elettrica_svg(layout, CALCOLI); plan_svg_path = pdfs / "D5-planimetria-elettrica.svg"; plan_svg_path.write_text(plan_svg, encoding="utf-8"); export_planimetria_pdf(plan_svg, pdfs / "D5-planimetria-elettrica.pdf")
    d7 = build_d7_outputs(layout, pdfs, 44.35, 8.5, date_text="2026-06-21")
    _pngs_to_pdf([Path(item) for item in d7["png"]], pdfs / "D7-3d-frames.pdf")
    graph = build_graph(type("Commessa", (), {"id": "dossena", "codice": "dossena", "potenza_kwp_dc": 7.44, "potenza_kw_ac": 6.0, "fasi": "trifase", "accumulo": False})(), {**SLOTS, **CALCOLI})
    d1_svg = graph_to_svg(graph); (pdfs / "D1-unifilare.svg").write_text(d1_svg, encoding="utf-8"); export_unifilare_pdf(d1_svg, pdfs / "D1-unifilare.pdf")
    d3_commessa = type("Commessa", (), {"potenza_kw_ac": 6.0, "inverter_json": json.dumps({"mppt": 3}), "connessione_json": json.dumps({"fasi": "trifase"}), "accumulo_json": "{}"})()
    qgraph = build_quadri_graph(d3_commessa, {**SLOTS, **CALCOLI}); d3_svg = quadri_to_svg(qgraph); (pdfs / "D3-schema-quadri.svg").write_text(d3_svg, encoding="utf-8"); export_quadri_pdf(d3_svg, pdfs / "D3-schema-quadri.pdf")
    structural = calculate_structural_case({"id": "dossena", "site": {"vb0_m_s": 28, "a0_m": 1000, "ks": .54, "altitude_m": 30, "exposure_category": "III", "qsk_kN_m2": 1.0, "latitude": 44.35, "longitude": 8.5, "seismic_nodes": []}, "geometry": {"height_m": 6, "inclination_deg": 30, "cp": 1.2, "cd": 1}, "mounting": {"system": "DA VERIFICARE", "capacity_source": "DA INSERIRE DAL CONFIGURATORE"}, "module_weight_kg": 21.5, "structure_weight_kg": 8, "module_area_m2": 1.95})
    d6_svg = report_svg(structural); (pdfs / "D6-strutturale.svg").write_text(d6_svg, encoding="utf-8"); export_structural_pdf(d6_svg, pdfs / "D6-strutturale.pdf")
    relation_paragraphs = [f"Committente: {DOSSENA['committente']}", f"Ubicazione: {DOSSENA['ubicazione']}", f"Impianto: {DOSSENA['potenza_kwp']} kWp DC / {DOSSENA['potenza_kw_ac']} kW AC", f"Moduli: {DOSSENA['moduli']}", f"Inverter: {DOSSENA['inverter']}", "Normative: CEI 0-21; CEI 64-8; CEI 82-25; DM 37/08 · da verificare per edizione e applicabilita.", STATO, "Dati non disponibili: POD, coordinate precise, produzione, anagrafica accise e capacita di montaggio · DA COMPLETARE."]
    write_docx(editable / "relazione-tecnica.docx", "Relazione tecnica FV · Dossena", relation_paragraphs); _write_report_pdf(pdfs / "relazione-tecnica.pdf", "Relazione tecnica FV · Dossena", [("Potenza", "7.44 kWp DC / 6.0 kW AC"), ("Moduli", DOSSENA["moduli"]), ("Inverter", DOSSENA["inverter"]), ("Stato", STATO)])
    calc_rows = [["Voce", "Valore", "Stato"], ["DG", "In 16 A · curva C · 4P", "DA VALIDARE"], ["Differenziale FV", "Idn 300 mA · Tipo A", "DA VALIDARE"], ["Cavo DC", "H1Z2Z2-K · 4 mmq", "DA VALIDARE"], ["Sezionatore DC", "16 A · 690 V DC", "DA VALIDARE"], ["SPI/DDI", "ABB CM-UFD.M22", "DA VALIDARE"], ["Cadute", "0.22% / 0.47% · ancoraggio Dossena", "VER / PERITO"]]
    write_docx(editable / "calcoli-esecutivi.docx", "Relazione di calcolo elettrico · Dossena", [" · ".join(map(str, row)) for row in calc_rows] + [STATO]); _write_report_pdf(pdfs / "calcoli-esecutivi.pdf", "Relazione di calcolo elettrico · Dossena", [(row[0], row[1]) for row in calc_rows[1:]])
    terra_rows = ["Impianto di terra e equipotenziale", "Collegamenti PE, masse, SPD e continuita: DA COMPLETARE.", "Verificare resistenza di terra, sezioni e coordinamento protezioni con il perito.", STATO]
    write_docx(editable / "relazione-impianto-terra.docx", "Relazione impianto di terra · Dossena", terra_rows); _write_report_pdf(pdfs / "relazione-impianto-terra.pdf", "Relazione impianto di terra · Dossena", [("Stato", STATO), ("Dati", "DA COMPLETARE")])
    write_xlsx(editable / "computo-metrico.xlsx", "Computo", [["Voce", "Unita", "Quantita", "Prezzo", "Importo", "Nota"], ["Moduli FV", "pz", 32, "DA COMPLETARE", "DA COMPLETARE", "moduli reali da scheda"], ["Inverter", "pz", 3, "DA COMPLETARE", "DA COMPLETARE", "1 x 3300 Wp + 2 x 3000 Wp"], ["Cavo DC H1Z2Z2-K 4 mmq", "m", "DA COMPLETARE", "DA COMPLETARE", "DA COMPLETARE", "misure cantiere"], ["Struttura", "lotto", 1, "DA COMPLETARE", "DA COMPLETARE", "configuratore produttore"], ["Cartiglio", "", "", "", "", STATO]])
    _write_report_pdf(pdfs / "computo-metrico.pdf", "Computo metrico estimativo · Dossena", [("Moduli", "32 · prezzi DA COMPLETARE"), ("Inverter", "3 · prezzi DA COMPLETARE"), ("Struttura", "DA COMPLETARE")])
    dxf_sources = [("D1-unifilare.svg", "D1-unifilare.dxf", "Schema unifilare"), ("D3-schema-quadri.svg", "D3-schema-quadri.dxf", "Schema quadri"), ("D4-layout-moduli.svg", "D4-layout-moduli.dxf", "Layout moduli"), ("D5-planimetria-elettrica.svg", "D5-planimetria-elettrica.dxf", "Planimetria elettrica"), ("D6-strutturale.svg", "D6-strutturale.dxf", "Tavola strutturale")]
    for source, target, title in dxf_sources:
        svg_to_dxf(pdfs / source, editable / target, title)
    entries = [
        {"codice": "D1", "titolo": "Schema unifilare", "formato": "DXF + PDF", "stato": STATO}, {"codice": "D3", "titolo": "Schema quadri", "formato": "DXF + PDF", "stato": STATO}, {"codice": "D4", "titolo": "Layout moduli", "formato": "DXF + PDF", "stato": STATO}, {"codice": "D5", "titolo": "Planimetria elettrica", "formato": "DXF + PDF", "stato": STATO}, {"codice": "D6", "titolo": "Strutturale", "formato": "DXF + PDF", "stato": "bozza DA VALIDARE STRUTTURISTA"}, {"codice": "D7", "titolo": "3D visivo", "formato": "HTML + PNG + PDF", "stato": "non bancabile"}, {"codice": "R1", "titolo": "Relazione tecnica", "formato": "DOCX + PDF", "stato": STATO}, {"codice": "R2", "titolo": "Calcoli esecutivi", "formato": "DOCX + PDF", "stato": STATO}, {"codice": "R3", "titolo": "Impianto di terra", "formato": "DOCX + PDF", "stato": STATO}, {"codice": "C1", "titolo": "Computo metrico", "formato": "XLSX + PDF", "stato": STATO}]
    with (out / "elenco-elaborati.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["codice", "titolo", "formato", "stato"]); writer.writeheader(); writer.writerows(entries)
    (out / "console-perito.json").write_text(json.dumps({"commessa": DOSSENA, "status": "READY_FOR_PERITO_REVIEW", "review_required": True, "signature": {"software": False, "perito": "DA INSERIRE"}, "actions": ["rivedi", "annota", "sostituisci dati", "firma e deposita"]}, indent=2), encoding="utf-8")
    (out / "README.md").write_text(f"# Fascicolo D8 · Dossena\n\n{STATO}.\n\nI DXF, DOCX e XLSX sono editabili dal perito. Dati non disponibili sono marcati DA COMPLETARE. La firma resta del professionista.\n", encoding="utf-8")
    preview_entries = entries
    _preview_index(out / "anteprima-fascicolo.pdf", preview_entries)
    from pypdf import PdfWriter
    writer = PdfWriter(); writer.append(str(out / "anteprima-fascicolo.pdf"))
    for name in ["relazione-tecnica.pdf", "calcoli-esecutivi.pdf", "D1-unifilare.pdf", "D3-schema-quadri.pdf", "D4-layout-moduli.pdf", "D5-planimetria-elettrica.pdf", "D6-strutturale.pdf", "D7-3d-frames.pdf", "relazione-impianto-terra.pdf", "computo-metrico.pdf"]:
        writer.append(str(pdfs / name))
    writer.write(str(out / "anteprima-fascicolo-completo.pdf"))
    return {"directory": str(out), "editable": sorted(str(path) for path in editable.iterdir()), "preview": str(out / "anteprima-fascicolo-completo.pdf"), "entries": entries}
