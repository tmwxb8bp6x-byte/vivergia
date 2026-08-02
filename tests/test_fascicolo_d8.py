import zipfile

from pypdf import PdfReader

from disegni.fascicolo_d8 import build_fascicolo


def test_d8_dossena_contains_editable_bundle_and_preview(tmp_path):
    result = build_fascicolo(tmp_path / "dossena")
    editable = result["editable"]
    names = {path.rsplit("/", 1)[-1] for path in editable}
    assert {"D1-unifilare.dxf", "D3-schema-quadri.dxf", "D4-layout-moduli.dxf", "D5-planimetria-elettrica.dxf", "D6-strutturale.dxf"} <= names
    assert {"relazione-tecnica.docx", "calcoli-esecutivi.docx", "relazione-impianto-terra.docx", "computo-metrico.xlsx"} <= names
    for name in ("relazione-tecnica.docx", "calcoli-esecutivi.docx", "relazione-impianto-terra.docx", "computo-metrico.xlsx"):
        with zipfile.ZipFile(tmp_path / "dossena" / "editabili" / name) as archive:
            assert archive.testzip() is None
    preview = PdfReader(result["preview"])
    assert len(preview.pages) >= 10
    assert (tmp_path / "dossena" / "elenco-elaborati.csv").exists()
    assert (tmp_path / "dossena" / "console-perito.json").exists()
