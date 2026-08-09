"""Controlli runtime Q100 per il perimetro grafico FV.

I controlli producono evidenza PASS/VER/FAIL senza modificare il layout e
senza trasformare una verifica grafica in un claim di bancabilita'.
"""
from __future__ import annotations

import json
import math
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any


FIXTURE_ROOT = Path(__file__).resolve().parents[1] / "tests" / "fixtures"
DEFAULT_GOLDEN_ZIP = Path.home() / "Downloads" / "VIVERGIA-Q100-GOLDEN-DATASET-GRAFICA-FV-20260808-CLEAN.zip"
BOZZA = "BOZZA DA VALIDARE"


def _overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    return a[0] < b[0] + b[2] and a[0] + a[2] > b[0] and a[1] < b[1] + b[3] and a[1] + a[3] > b[1]


def _inside_polygon(point: tuple[float, float], polygon: list[list[float]]) -> bool:
    x, y = point
    inside = False
    for first, second in zip(polygon, polygon[1:] + polygon[:1]):
        x1, y1 = first
        x2, y2 = second
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-12) + x1:
            inside = not inside
    return inside


def collision_check(layout: dict[str, Any]) -> dict[str, Any]:
    """Controlla moduli/ostacoli, bordo falda e collisioni tra moduli."""
    violations: list[dict[str, Any]] = []
    for segment in layout.get("segments", []):
        polygon = segment.get("polygon_m")
        min_x = min((p[0] for p in polygon), default=0.0) if polygon else 0.0
        max_x = max((p[0] for p in polygon), default=segment.get("roof_width_m", 0.0)) if polygon else float(segment.get("roof_width_m", 0.0))
        min_y = min((p[1] for p in polygon), default=0.0) if polygon else 0.0
        max_y = max((p[1] for p in polygon), default=segment.get("roof_length_m", 0.0)) if polygon else float(segment.get("roof_length_m", 0.0))
        modules = segment.get("modules", [])
        rectangles = []
        for module in modules:
            rect = (float(module["x_m"]), float(module["y_m"]), float(module["width_m"]), float(module["length_m"]))
            rectangles.append((module, rect))
            corners = [(rect[0], rect[1]), (rect[0] + rect[2], rect[1]), (rect[0], rect[1] + rect[3]), (rect[0] + rect[2], rect[1] + rect[3])]
            if rect[0] < min_x or rect[1] < min_y or rect[0] + rect[2] > max_x or rect[1] + rect[3] > max_y:
                violations.append({"tipo": "BORDO_FALDA", "segmento": segment["id"], "modulo": module["id"], "posizione": [rect[0], rect[1]]})
            if polygon and not all(_inside_polygon(corner, polygon) for corner in corners):
                violations.append({"tipo": "ZONA_NON_POSABILE", "segmento": segment["id"], "modulo": module["id"], "posizione": [rect[0], rect[1]]})
        for index, (module, rect) in enumerate(rectangles):
            for other, other_rect in rectangles[index + 1:]:
                if _overlap(rect, other_rect):
                    violations.append({"tipo": "COLLISIONE_MODULI", "segmento": segment["id"], "moduli": [module["id"], other["id"]], "posizione": [rect[0], rect[1]]})
            for obstacle in segment.get("obstacles_m", []):
                clearance = float(obstacle.get("clearance_m", 0.0))
                obstacle_rect = (float(obstacle["x_m"]) - clearance, float(obstacle["y_m"]) - clearance, float(obstacle["width_m"]) + 2 * clearance, float(obstacle["length_m"]) + 2 * clearance)
                if _overlap(rect, obstacle_rect):
                    violations.append({"tipo": "COLLISIONE_OSTACOLO", "segmento": segment["id"], "modulo": module["id"], "ostacolo": obstacle["id"], "posizione": [rect[0], rect[1]]})
    return {"controllo": "collision_check_runtime", "stato": "PASS" if not violations else "FAIL", "violazioni": violations, "cartiglio": BOZZA}


def _pixel_check(path: Path) -> dict[str, Any]:
    from PIL import Image, ImageStat
    image = Image.open(path).convert("RGB")
    stat = ImageStat.Stat(image)
    spread = sum(stat.stddev) / 3
    non_white = sum(1 for pixel in image.resize((80, 60)).getdata() if min(pixel) < 245)
    return {"pixel_non_bianchi": non_white, "varianza_media": round(spread, 2), "non_vuota": non_white > 20 and spread > 2}


def _playwright_bbox_check(page: Any) -> dict[str, Any]:
    """Valida i bbox dichiarati dal DOM prodotto dal generatore reale.

    I contenitori possono contenere elementi figli (falda/moduli e
    clearance/ostacolo); le sovrapposizioni parziali tra elementi non contenuti
    sono invece un errore grafico.
    """
    return page.evaluate(
        """() => {
          const nodes = [...document.querySelectorAll('[data-q100-bbox]')];
          const boxes = nodes.map((el, index) => {
            const values = (el.getAttribute('data-q100-bbox') || '').split(',').map(Number);
            const bad = values.length !== 4 || values.some(n => !Number.isFinite(n) || n < 0 || (n === 0 && (values[2] === 0 || values[3] === 0)));
            return {index, type: el.getAttribute('data-q100-type') || '', values, bad};
          });
          const contains = (a, b) => b[0] >= a[0] && b[1] >= a[1] && b[0] + b[2] <= a[0] + a[2] && b[1] + b[3] <= a[1] + a[3];
          const intersects = (a, b) => a[0] < b[0] + b[2] && a[0] + a[2] > b[0] && a[1] < b[1] + b[3] && a[1] + a[3] > b[1];
          const partial = [];
          for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
            if (boxes[i].bad || boxes[j].bad) continue;
            const a = boxes[i].values, b = boxes[j].values;
            if (intersects(a, b) && !contains(a, b) && !contains(b, a)) partial.push({a: boxes[i], b: boxes[j]});
          }
          return {count: boxes.length, malformed: boxes.filter(x => x.bad), partial_overlaps: partial};
        }"""
    )


def screenshot_check(sources: dict[str, dict[str, Any] | str | Path], output_dir: str | Path) -> dict[str, Any]:
    """Renderizza gli output SVG/HTML reali con Playwright e valida i bbox DOM."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        for name, raw in sources.items():
            metadata = raw if isinstance(raw, dict) else {"path": raw}
            source = Path(metadata["path"])
            provenance = {key: metadata[key] for key in ("generator", "function") if key in metadata}
            if not source.exists():
                results[name] = {"stato": "VER", "motivo": "sorgente runtime assente", "source": str(source), **provenance}
                continue
            try:
                if source.suffix.lower() == ".pdf":
                    results[name] = {"stato": "VER", "bbox_check": "VER_PDF_NON_HTML_SVG", "source": str(source), "nota": "Il controllo screenshot stretto usa solo output SVG/HTML aperti da Playwright.", **provenance}
                    continue
                page.goto(source.resolve().as_uri(), wait_until="load", timeout=20000)
                page.wait_for_timeout(300)
                target = out / f"{name}.png"
                page.screenshot(path=str(target), full_page=False)
                pixels = _pixel_check(target)
                bbox = _playwright_bbox_check(page)
                if not bbox["count"]:
                    bbox_status = "VER_NO_BBOX_METADATA"
                elif bbox["malformed"] or bbox["partial_overlaps"]:
                    bbox_status = "FAIL"
                else:
                    bbox_status = "PASS"
                results[name] = {"stato": "PASS" if pixels["non_vuota"] and bbox_status == "PASS" else ("FAIL" if bbox_status == "FAIL" else "VER"), "pixel_check": pixels, "bbox_check": bbox_status, "bbox": bbox, "source": str(source), "evidence": str(target), **provenance}
            except Exception as exc:
                results[name] = {"stato": "FAIL", "source": str(source), "errore": f"{type(exc).__name__}: {exc}"}
        browser.close()
    return {"controllo": "screenshot_tavole_d1_d8_runtime", "stato": "FAIL" if any(item["stato"] == "FAIL" for item in results.values()) else ("PASS" if results and all(item["stato"] == "PASS" for item in results.values()) else "VER"), "tavole": results, "cartiglio": BOZZA}


def three_render_smoke(html_path: str | Path, scene_path: str | Path, output_path: str | Path) -> dict[str, Any]:
    html = Path(html_path)
    scene = Path(scene_path)
    if not html.exists() or not scene.exists():
        return {"controllo": "three_render_smoke_runtime", "stato": "VER", "motivo": "HTML o scena runtime assente", "cartiglio": BOZZA}
    scene_data = json.loads(scene.read_text(encoding="utf-8"))
    asset_count = len((scene_data.get("scene") or {}).get("modules", [])) + 1
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        try:
            page.goto(html.resolve().as_uri(), wait_until="load", timeout=20000)
            page.wait_for_timeout(500)
            target = Path(output_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(target), full_page=False)
            pixels = _pixel_check(target)
            return {"controllo": "three_render_smoke_runtime", "stato": "PASS" if pixels["non_vuota"] and asset_count > 1 else "FAIL", "asset_count": asset_count, "camera": "runtime pagina locale", "pixel_check": pixels, "source": str(html), "evidence": str(target), "cartiglio": BOZZA}
        except Exception as exc:
            return {"controllo": "three_render_smoke_runtime", "stato": "FAIL", "errore": f"{type(exc).__name__}: {exc}", "cartiglio": BOZZA}
        finally:
            browser.close()


def run_q100_runtime(golden_zip: str | Path = DEFAULT_GOLDEN_ZIP, output_dir: str | Path = "/tmp/vivergia-q100-runtime") -> dict[str, Any]:
    """Esegue i controlli su output prodotti dalle funzioni grafiche reali."""
    from types import SimpleNamespace
    from disegni.layout_moduli import build_layout, layout_to_svg
    from disegni.planimetria_elettrica import planimetria_elettrica_svg
    from disegni.schemi_quadri import build_quadri_graph, quadri_to_svg
    from disegni.three_production import build_three_production_demo
    from disegni.unifilare_generatore import build_graph, graph_to_svg
    from strutturale.motore import calculate_structural_case, report_svg

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    fixture = json.loads((FIXTURE_ROOT / "q100_via_bidone_expected.json").read_text(encoding="utf-8"))
    layout = build_layout(fixture["project"], fixture["segments"], fixture["module"], source="Q100 fixture Via Bidone")
    collision = collision_check(layout)
    commessa = SimpleNamespace(
        potenza_kwp_dc=7.44, potenza_kw_ac=6.0,
        moduli_json=json.dumps({"sottocampi": [{"id": "S1", "moduli": 6, "potenza_wp": 7440}]}),
        inverter_json=json.dumps({"mppt": 1}),
        connessione_json=json.dumps({"fasi": "trifase"}),
        fonte_json="{}", accumulo_json="{}",
    )
    slots = {"stringhe": [{"id": "S1", "moduli": 6, "potenza_wp": 7440}], "uscite_inverter": [{"id": "INV1", "cavo_tipo": "FG7(O)R", "sezione_mm2": 6}], "unifilare_slots": {"DG_In_A": 32}}
    generated = out / "generated-tavole"
    generated.mkdir(parents=True, exist_ok=True)
    real_outputs = {
        "D1": generated / "D1-unifilare.svg",
        "D3": generated / "D3-schema-quadri.svg",
        "D4": generated / "D4-layout-moduli.svg",
        "D5": generated / "D5-planimetria-elettrica.svg",
        "D6": generated / "D6-strutturale.svg",
    }
    real_outputs["D1"].write_text(graph_to_svg(build_graph(commessa, slots)), encoding="utf-8")
    real_outputs["D3"].write_text(quadri_to_svg(build_quadri_graph(commessa, slots)), encoding="utf-8")
    real_outputs["D4"].write_text(layout_to_svg(layout), encoding="utf-8")
    real_outputs["D5"].write_text(planimetria_elettrica_svg(layout, {"stringhe": slots["stringhe"], "uscite_inverter": slots["uscite_inverter"]}), encoding="utf-8")
    structural = calculate_structural_case({"id": "q100-via-bidone", "site": {"vb0_m_s": 28, "a0_m": 1000, "ks": .54, "altitude_m": 30, "exposure_category": "III", "qsk_kN_m2": 1.0, "latitude": 45.07, "longitude": 7.68, "seismic_nodes": []}, "geometry": {"height_m": 6, "inclination_deg": 30, "cp": 1.2, "cd": 1}, "mounting": {"system": "DA VERIFICARE", "capacity_source": "DA INSERIRE DAL CONFIGURATORE"}, "module_weight_kg": 21.5, "structure_weight_kg": 8, "module_area_m2": 1.95})
    real_outputs["D6"].write_text(report_svg(structural), encoding="utf-8")
    three_dir = out / "via_bidone_three"
    three = build_three_production_demo(layout, three_dir, 45.07, 7.68)
    three_check = three_render_smoke(three["html"], three_dir / "three-scene.json", out / "via_bidone_three.png")
    tavole = {
        "D1": {"path": real_outputs["D1"], "generator": "disegni/unifilare_generatore.py", "function": "graph_to_svg"},
        "D2": {"path": Path("tests/fixtures/q100_d2_missing.svg"), "generator": "non presente", "function": "VER"},
        "D3": {"path": real_outputs["D3"], "generator": "disegni/schemi_quadri.py", "function": "quadri_to_svg"},
        "D4": {"path": real_outputs["D4"], "generator": "disegni/layout_moduli.py", "function": "layout_to_svg"},
        "D5": {"path": real_outputs["D5"], "generator": "disegni/planimetria_elettrica.py", "function": "planimetria_elettrica_svg"},
        "D6": {"path": real_outputs["D6"], "generator": "strutturale/motore.py", "function": "report_svg"},
        "D7": {"path": three["html"], "generator": "disegni/three_production.py", "function": "_production_html"},
        "D8": {"path": Path("storage/fascicoli/dossena/anteprima-fascicolo-completo.pdf"), "generator": "disegni/fascicolo_d8.py", "function": "VER_PDF"},
    }
    screenshots = screenshot_check(tavole, out / "tavole")
    source_names = ("D1", "D3", "D4", "D5", "D6", "D7")
    source_states = {name: screenshots["tavole"][name]["stato"] for name in source_names}
    d8_via_sorgente = {"controllo": "d8_via_sorgente", "stato": "PASS_VIA_SORGENTE" if all(state == "PASS" for state in source_states.values()) else "VER", "sorgenti": source_states, "pdf": "storage/fascicoli/dossena/anteprima-fascicolo-completo.pdf", "nota": "Il PDF non viene analizzato nel DOM: D8 eredita solo dalla validazione Playwright delle sorgenti SVG/HTML reali.", "cartiglio": BOZZA}
    cases = {
        "via_bidone_cad_3d_tetti": {"collision_check": collision, "three_render_smoke": three_check, "screenshot_tavole": {"stato": "VER_NON_APPLICABILE", "motivo": "caso golden contiene output grafici ma non input tavole completo eseguibile"}},
        "dossena_regressione_d1_d8": {"collision_check": {"stato": "VER_INPUT_LAYOUT_NON_ASSOCIATO"}, "three_render_smoke": {"stato": "VER_INPUT_SCENA_NON_ASSOCIATO"}, "screenshot_tavole": screenshots, "d8_via_sorgente": d8_via_sorgente},
    }
    return {"nome": "VIVERGIA_Q100_RUNTIME_GRAPHICS", "generated_at": datetime.now().isoformat(timespec="seconds"), "golden_zip": str(Path(golden_zip)), "golden_zip_present": Path(golden_zip).exists(), "stato": "FAIL" if any(item.get("stato") == "FAIL" for case in cases.values() for check in case.values() if isinstance(check, dict) for item in [check]) else "VER", "controlli": {"collision_check": collision, "screenshot_tavole": screenshots, "three_render_smoke": three_check, "d8_via_sorgente": d8_via_sorgente}, "casi": cases, "hard_limits": ["Solo grafica/CAD/3D", "Output BOZZA DA VALIDARE", "Nessuna firma, trasmissione, deposito o bancabilita' automatica"], "cartiglio": BOZZA}
