"""Controlli runtime Q100 per il perimetro grafico FV.

I controlli producono evidenza PASS/VER/FAIL senza modificare il layout e
senza trasformare una verifica grafica in un claim di bancabilita'.
"""
from __future__ import annotations

import json
import math
import subprocess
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


def screenshot_check(sources: dict[str, str | Path], output_dir: str | Path) -> dict[str, Any]:
    """Renderizza sorgenti locali con Playwright e verifica pixel; il controllo
    bbox resta VER se l'artefatto non espone metadati grafici per elementi.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        for name, raw in sources.items():
            source = Path(raw)
            if not source.exists():
                results[name] = {"stato": "VER", "motivo": "sorgente runtime assente", "source": str(source)}
                continue
            try:
                if source.suffix.lower() == ".pdf":
                    target = out / f"{name}.png"
                    prefix = target.with_suffix("")
                    command = ["pdftoppm", "-png", "-f", "1", "-singlefile", str(source), str(prefix)]
                    subprocess.run(command, check=True, capture_output=True, text=True, timeout=30)
                    pixels = _pixel_check(target)
                    results[name] = {"stato": "VER", "pixel_check": pixels, "bbox_check": "VER_PDF_BBOX_NON_DISPONIBILE", "source": str(source), "evidence": str(target), "nota": "Prima pagina renderizzata con pdftoppm; bounding-box semantici non presenti nel PDF."}
                    continue
                page.goto(source.resolve().as_uri(), wait_until="load", timeout=20000)
                page.wait_for_timeout(300)
                target = out / f"{name}.png"
                page.screenshot(path=str(target), full_page=False)
                pixels = _pixel_check(target)
                bbox_count = page.locator("[data-q100-bbox]").count()
                bbox_status = "PASS" if bbox_count else "VER_NO_BBOX_METADATA"
                results[name] = {"stato": "PASS" if pixels["non_vuota"] and bbox_status == "PASS" else "VER", "pixel_check": pixels, "bbox_check": bbox_status, "source": str(source), "evidence": str(target)}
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
    """Esegue i tre controlli sui runtime disponibili e registra VER quando
    il golden contiene solo evidenza documentale, non input eseguibile.
    """
    from disegni.layout_moduli import build_layout
    from disegni.three_production import build_three_production_demo

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    fixture = json.loads((FIXTURE_ROOT / "q100_via_bidone_expected.json").read_text(encoding="utf-8"))
    layout = build_layout(fixture["project"], fixture["segments"], fixture["module"], source="Q100 fixture Via Bidone")
    collision = collision_check(layout)
    three_dir = out / "via_bidone_three"
    three = build_three_production_demo(layout, three_dir, 45.07, 7.68)
    three_check = three_render_smoke(three["html"], three_dir / "three-scene.json", out / "via_bidone_three.png")
    tavole = {
        "D1": Path("storage/fascicoli/dossena/pdf-elaborati/D1-unifilare.svg"),
        "D2": Path("tests/fixtures/q100_d2_missing.svg"),
        "D3": Path("storage/fascicoli/dossena/pdf-elaborati/D3-schema-quadri.svg"),
        "D4": Path("storage/fascicoli/dossena/pdf-elaborati/D4-layout-moduli.svg"),
        "D5": Path("storage/fascicoli/dossena/pdf-elaborati/D5-planimetria-elettrica.svg"),
        "D6": Path("storage/fascicoli/dossena/pdf-elaborati/D6-strutturale.svg"),
        "D7": Path("storage/fascicoli/dossena/pdf-elaborati/modello-3d-teatro.html"),
        "D8": Path("storage/fascicoli/dossena/anteprima-fascicolo-completo.pdf"),
    }
    screenshots = screenshot_check(tavole, out / "tavole")
    cases = {
        "via_bidone_cad_3d_tetti": {"collision_check": collision, "three_render_smoke": three_check, "screenshot_tavole": {"stato": "VER_NON_APPLICABILE", "motivo": "caso golden contiene output grafici ma non input tavole completo eseguibile"}},
        "dossena_regressione_d1_d8": {"collision_check": {"stato": "VER_INPUT_LAYOUT_NON_ASSOCIATO"}, "three_render_smoke": {"stato": "VER_INPUT_SCENA_NON_ASSOCIATO"}, "screenshot_tavole": screenshots},
    }
    return {"nome": "VIVERGIA_Q100_RUNTIME_GRAPHICS", "generated_at": datetime.now().isoformat(timespec="seconds"), "golden_zip": str(Path(golden_zip)), "golden_zip_present": Path(golden_zip).exists(), "stato": "FAIL" if any(item.get("stato") == "FAIL" for case in cases.values() for check in case.values() if isinstance(check, dict) for item in [check]) else "VER", "controlli": {"collision_check": collision, "screenshot_tavole": screenshots, "three_render_smoke": three_check}, "casi": cases, "hard_limits": ["Solo grafica/CAD/3D", "Output BOZZA DA VALIDARE", "Nessuna firma, trasmissione, deposito o bancabilita' automatica"], "cartiglio": BOZZA}
