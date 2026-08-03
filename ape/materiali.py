"""Materiali e trasmittanze per il modello ISO 6946.

I lambda inclusi sono valori iniziali da fonti secondarie; ogni stratigrafia
porta quindi il flag VER e richiede conferma del termotecnico.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .coefficienti import record


@dataclass(frozen=True)
class Material:
    nome: str
    lambda_w_mk: float
    fonte: str = "libreria provvisoria da fonti secondarie"
    stato: str = "VER"


_MATERIALS = {
    "calcestruzzo": Material("calcestruzzo", 2.10),
    "laterizio_forato": Material("laterizio_forato", 0.43),
    "malta": Material("malta", 0.70),
    "intonaco": Material("intonaco", 0.70),
    "lana_roccia": Material("lana_roccia", 0.036),
    "eps": Material("eps", 0.036),
    "xps": Material("xps", 0.034),
    "legno": Material("legno", 0.13),
    "cartongesso": Material("cartongesso", 0.25),
    "vetro": Material("vetro", 1.00),
}


def default_materials() -> dict[str, Material]:
    return dict(_MATERIALS)


def material_from_layer(layer: dict[str, Any]) -> Material:
    material = layer.get("material")
    if isinstance(material, Material):
        return material
    if layer.get("lambda_w_mk") is not None:
        return Material(str(material or "materiale_custom"), float(layer["lambda_w_mk"]), "input termotecnico", "VER")
    m6_value, source = record("lambda_uni10351.json", str(material))
    if isinstance(m6_value, dict) and m6_value.get("lambda_W_mK") is not None:
        manifest = source.get("manifest", {})
        return Material(
            str(material),
            float(m6_value["lambda_W_mK"]),
            manifest.get("fonte", "UNI 10351:2021"),
            manifest.get("stato", "OK_M6"),
        )
    try:
        return _MATERIALS[str(material).lower()]
    except KeyError as exc:
        raise ValueError(f"Materiale non presente nella libreria: {material}") from exc


def stratigraphy_u(layers: list[dict[str, Any]], *, rsi: float = 0.13, rse: float = 0.04) -> dict[str, Any]:
    """Calculates U = 1 / (Rsi + sum(d/lambda) + Rse), ISO 6946."""
    if not layers:
        raise ValueError("La stratigrafia deve contenere almeno uno strato")
    rsi_m6, rsi_source = record("resistenze_superficiali.json", "Rsi")
    rse_m6, rse_source = record("resistenze_superficiali.json", "Rse")
    rsi_value = float(rsi_m6) if rsi_m6 is not None else float(rsi)
    rse_value = float(rse_m6) if rse_m6 is not None else float(rse)
    details = []
    resistance = rsi_value + rse_value
    for layer in layers:
        material = material_from_layer(layer)
        thickness_m = float(layer.get("spessore_m") or float(layer.get("spessore_mm", 0)) / 1000)
        if thickness_m <= 0 or material.lambda_w_mk <= 0:
            raise ValueError("Spessore e lambda devono essere positivi")
        r = thickness_m / material.lambda_w_mk
        resistance += r
        details.append({"materiale": asdict(material), "spessore_m": thickness_m, "R_m2K_W": round(r, 6)})
    fallback_state = "OK_M6" if rsi_m6 is not None and rse_m6 is not None else "VER_FALLBACK_RSI_RSE_MANCANTI"
    return {"U_W_m2K": round(1 / resistance, 4), "R_tot_m2K_W": round(resistance, 6), "layers": details, "stato": "VER" if fallback_state.startswith("VER_") else fallback_state, "fallback_stato": fallback_state, "note": "Rsi/Rse da UNI EN ISO 6946/UNI/TS 11300-1; fallback esplicito se il dataset M6 non è popolato.", "Rsi_m2K_W": rsi_value, "Rse_m2K_W": rse_value, "rsi_provenienza": rsi_source, "rse_provenienza": rse_source}
