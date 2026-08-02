"""Adapter read-only per il catalogo SQLite D2 da 70k prodotti.

Il DB e' una sorgente dati tecnica: se un campo non esiste nel catalogo resta
``None`` e non viene inventato. I cinque seed D2 sono il fallback esplicito.
"""
from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .seeds import parse_seeds


DEFAULT_DB = Path(__file__).resolve().parents[1] / "storage" / "catalogo_prodotti_70k.sqlite"


@dataclass(frozen=True)
class CatalogModule:
    nome: str
    marca: str
    pmax_w: float | None
    vmp_v: float | None
    imp_a: float | None
    voc_v: float | None
    isc_a: float | None
    alpha_sc: float | None
    beta_oc: float | None
    gamma_r: float | None
    celle: int | None
    lung_m: float | None
    larg_m: float | None
    area_m2: float | None
    bifacciale: bool
    peso_kg: float | None
    fonte: str
    fallback: bool = False

    def layout_dimensions(self) -> dict[str, float | None]:
        return {"length_mm": self.lung_m * 1000 if self.lung_m else None, "width_mm": self.larg_m * 1000 if self.larg_m else None, "weight_kg": self.peso_kg}


@dataclass(frozen=True)
class CatalogInverter:
    nome: str
    marca: str
    pac_w: float | None
    pdc_w: float | None
    vdc_nom_v: float | None
    vdc_max_v: float | None
    mppt_min_v: float | None
    mppt_max_v: float | None
    fonte: str
    fallback: bool = False


def _brand(name: str) -> str:
    return name.split("__", 1)[0].replace("_", " ").strip()


def _db_path(path: str | Path | None) -> Path:
    candidate = Path(path) if path else DEFAULT_DB
    if candidate.exists():
        return candidate
    if path is not None:
        return candidate
    alternate = Path("/Users/lorisflorio/Documents/Vivergia/storage/catalogo_prodotti_70k.sqlite")
    if alternate.exists():
        return alternate
    return candidate


def find_modules(*, brand: str | None = None, pmax_w: float | None = None, tolerance_w: float = 80, limit: int = 20, db_path: str | Path | None = None) -> list[CatalogModule]:
    path = _db_path(db_path)
    if not path.exists():
        return _fallback_modules(brand=brand, pmax_w=pmax_w, limit=limit)
    clauses, values = [], []
    if brand:
        clauses.append("lower(nome) like ?"); values.append(f"%{brand.lower().replace(' ', '_')}%")
    if pmax_w is not None:
        clauses.append("Pmax_W between ? and ?"); values.extend([pmax_w - tolerance_w, pmax_w + tolerance_w])
    where = f" where {' and '.join(clauses)}" if clauses else ""
    with sqlite3.connect(path) as connection:
        rows = connection.execute(f"select nome,tecnologia,Pmax_W,Vmp_V,Imp_A,Voc_V,Isc_A,alpha_sc,beta_oc,gamma_r,celle_Ns,area_m2,lung_m,larg_m,bifacciale,PTC_W from moduli{where} order by abs(Pmax_W - ?) limit ?", [*values, pmax_w or 0, limit]).fetchall()
    return [_module_from_row(row, str(path)) for row in rows]


def find_inverters(*, brand: str | None = None, pac_w: float | None = None, tolerance_w: float = 1500, limit: int = 20, db_path: str | Path | None = None) -> list[CatalogInverter]:
    path = _db_path(db_path)
    if not path.exists():
        return _fallback_inverters(brand=brand, pac_w=pac_w, limit=limit)
    clauses, values = [], []
    if brand:
        clauses.append("lower(nome) like ?"); values.append(f"%{brand.lower().replace(' ', '_')}%")
    if pac_w is not None:
        clauses.append("Pac_W between ? and ?"); values.extend([pac_w - tolerance_w, pac_w + tolerance_w])
    where = f" where {' and '.join(clauses)}" if clauses else ""
    with sqlite3.connect(path) as connection:
        rows = connection.execute(f"select nome,Pac_W,Pdc_W,Vdc_nom_V,Vdc_max_V,mppt_min_V,mppt_max_V from inverter{where} order by abs(Pac_W - ?) limit ?", [*values, pac_w or 0, limit]).fetchall()
    return [_inverter_from_row(row, str(path)) for row in rows]


def select_module(*, brand: str | None = None, pmax_w: float | None = None, require_dimensions: bool = True, db_path: str | Path | None = None) -> CatalogModule:
    candidates = find_modules(brand=brand, pmax_w=pmax_w, limit=50, db_path=db_path)
    if require_dimensions:
        candidates = [item for item in candidates if item.lung_m and item.larg_m]
    candidates = candidates[:1]
    if not candidates:
        raise LookupError("Nessun modulo nel catalogo D2 o nei seed fallback")
    return candidates[0]


def select_inverter(*, brand: str | None = None, pac_w: float | None = None, db_path: str | Path | None = None) -> CatalogInverter:
    candidates = find_inverters(brand=brand, pac_w=pac_w, limit=1, db_path=db_path)
    if not candidates:
        raise LookupError("Nessun inverter nel catalogo D2 o nei seed fallback")
    return candidates[0]


def string_sizing(module: CatalogModule, inverter: CatalogInverter, *, min_modules: int = 1, max_modules: int = 30) -> dict[str, Any]:
    options = []
    for count in range(min_modules, max_modules + 1):
        vmp = (module.vmp_v or 0) * count
        voc = (module.voc_v or 0) * count
        in_mppt = (inverter.mppt_min_v or 0) <= vmp <= (inverter.mppt_max_v or float("inf")) if vmp else False
        under_vmax = voc <= (inverter.vdc_max_v or float("inf")) if voc else False
        if in_mppt and under_vmax:
            options.append({"moduli_per_stringa": count, "vmp_stringa_v": round(vmp, 2), "voc_stringa_v": round(voc, 2), "stato": "VER"})
    return {"module": asdict(module), "inverter": asdict(inverter), "options": options, "selected": options[0] if options else None, "status": "VER" if options else "DA VERIFICARE"}


def bom(module: CatalogModule, inverter: CatalogInverter, n_moduli: int, n_inverter: int = 1) -> dict[str, Any]:
    return {"moduli": {"nome": module.nome, "marca": module.marca, "quantita": n_moduli, "pmax_totale_w": round((module.pmax_w or 0) * n_moduli, 2), "dimensioni_m": [module.lung_m, module.larg_m], "peso_totale_kg": round(module.peso_kg * n_moduli, 2) if module.peso_kg is not None else None}, "inverter": {"nome": inverter.nome, "marca": inverter.marca, "quantita": n_inverter, "pac_totale_w": round((inverter.pac_w or 0) * n_inverter, 2)}, "note": "Campi assenti nel DB restano DA COMPLETARE."}


def _module_from_row(row: tuple[Any, ...], source: str) -> CatalogModule:
    return CatalogModule(row[0], _brand(row[0]), row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10], row[12], row[13], row[11], bool(row[14]), None, source)


def _inverter_from_row(row: tuple[Any, ...], source: str) -> CatalogInverter:
    return CatalogInverter(row[0], _brand(row[0]), row[1], row[2], row[3], row[4], row[5], row[6], source)


def _fallback_modules(*, brand: str | None, pmax_w: float | None, limit: int) -> list[CatalogModule]:
    result = []
    for item in parse_seeds():
        if item.kind != "module": continue
        if brand and brand.lower() not in item.brand.lower(): continue
        if pmax_w is not None and abs((item.fields.get("pmax_w") or 0) - pmax_w) > 80: continue
        result.append(CatalogModule(item.model, item.brand, item.fields.get("pmax_w"), item.fields.get("vmpp_v"), item.fields.get("impp_a"), item.fields.get("voc_v"), item.fields.get("isc_a"), item.fields.get("temp_coefficients", {}).get("Isc"), item.fields.get("temp_coefficients", {}).get("Voc"), item.fields.get("temp_coefficients", {}).get("Pmax"), None, (item.fields.get("length_mm") or 0) / 1000 or None, (item.fields.get("width_mm") or 0) / 1000 or None, None, False, item.fields.get("weight_kg"), "D2 seed fallback", True))
    return result[:limit]


def _fallback_inverters(*, brand: str | None, pac_w: float | None, limit: int) -> list[CatalogInverter]:
    result = []
    for item in parse_seeds():
        if item.kind != "inverter": continue
        if brand and brand.lower() not in item.brand.lower(): continue
        if pac_w is not None and abs((item.fields.get("pac_w") or 0) - pac_w) > 1500: continue
        result.append(CatalogInverter(item.model, item.brand, item.fields.get("pac_w"), item.fields.get("pdc_w"), None, item.fields.get("vmax_dc_v"), item.fields.get("mppt_vmin"), item.fields.get("mppt_vmax"), "D2 seed fallback", True))
    return result[:limit]
