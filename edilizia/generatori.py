"""Generatori degli elaborati AUTO_GEN della Fase 2.

Ogni generatore emette un artefatto anche quando l'input e' incompleto, ma in
quel caso il manifest lo dichiara esplicitamente. I documenti specialistici non
passano mai da questo modulo.
"""
from __future__ import annotations

import json
import shutil
from collections import Counter
from pathlib import Path
from typing import Any

from ape.caso_torino import _clima_torino, calculate_torino_case
from ape.motore import calculate_ape
from disegni.fascicolo_d8 import _preview_index, _write_report_pdf, write_docx, write_xlsx

from .flusso import FlussoPratica
from .modello import Elaborato, PraticaEdilizia


CARTIGLIO = "BOZZA DA VALIDARE/ASSEVERARE - IL SOFTWARE NON FIRMA"


def _json(path: Path, payload: dict[str, Any]) -> str:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


def _status(path: Path, stato: str, missing: list[str] | None = None) -> dict[str, Any]:
    return {"path": str(path), "stato": stato, "mancanti": missing or [], "cartiglio": CARTIGLIO}


def _find_real_reference(*names: str) -> list[str]:
    root = Path(__file__).parents[1]
    found = []
    for name in names:
        found.extend(str(p) for p in root.rglob(name) if "/storage/" not in p.as_posix())
    return found


def genera_inquadramento(pratica: PraticaEdilizia, out: Path) -> dict[str, Any]:
    refs = _find_real_reference("UR01*", "*inquadramento*urban*", "*vincol*")
    missing = ["coordinate geografiche", "estratto PRG", "CTR", "carta vincoli"] if not refs else []
    payload = {"elaborato": "UR", "immobile": pratica.immobile.__dict__, "fonti_locali": refs, "stato": "VER_DA_COMPLETARE" if missing else "GENERATO_DA_VALIDARE", "mancanti": missing, "cartiglio": CARTIGLIO}
    path = out / "UR-inquadramento-urbanistico.json"
    _json(path, payload)
    _write_report_pdf(out / "UR-inquadramento-urbanistico.pdf", "UR · Inquadramento urbanistico", [("Comune", pratica.immobile.comune), ("Indirizzo", pratica.immobile.indirizzo), ("Stato", payload["stato"]), ("Dati mancanti", ", ".join(missing) or "nessuno")])
    return _status(path, payload["stato"], missing) | {"pdf": str(out / "UR-inquadramento-urbanistico.pdf")}


def genera_visura(pratica: PraticaEdilizia, out: Path) -> dict[str, Any]:
    refs = _find_real_reference("*visura*", "*catast*")
    missing = [campo for campo in ("foglio", "particella", "subalterno") if not getattr(pratica.immobile, campo)]
    missing.extend(["verifica subalterni dell'intero studentato", "visura ufficiale da Catasto/SISTER"])
    payload = {"elaborato": "VISURA", "identificativi": {k: getattr(pratica.immobile, k) for k in ("comune", "foglio", "particella", "subalterno")}, "proprietario_da_documento": pratica.intervento.dati_tecnici.get("proprietario"), "legale_rappresentante": pratica.intervento.dati_tecnici.get("legale_rappresentante"), "fonti_locali": refs, "stato": "GENERATO_DA_VERIFICARE", "mancanti": missing, "cartiglio": CARTIGLIO}
    path = out / "VISURA-catastale.json"
    _json(path, payload)
    _write_report_pdf(out / "VISURA-catastale.pdf", "Visura catastale · bozza", [("Comune", pratica.immobile.comune), ("Identificativi", "foglio 187 · particella 130 · sub 104"), ("Proprietario", str(payload["proprietario_da_documento"])), ("Stato", payload["stato"])])
    return _status(path, payload["stato"], missing) | {"pdf": str(out / "VISURA-catastale.pdf")}


def _prezzo_prezzario(voce_key: str) -> dict[str, Any] | None:
    """Prezzo unitario VERO dal prezzario regionale (Piemonte 2025) per la voce-lavoro.
    Onesto: prezzo dal prezzario, quantita' dal progetto. Voce senza match o DB assente -> None."""
    keyword = {"demolizioni_m2": "demolizione", "murature_m2": "muratura", "copertura_m2": "manto di copertura"}
    kw = keyword.get(voce_key)
    if not kw:
        return None
    try:
        from .connettori import search_prices
        hits = search_prices(kw, limit=1)
        return hits[0] if hits else None
    except Exception:
        return None


def genera_computo(pratica: PraticaEdilizia, out: Path) -> dict[str, Any]:
    quantities = pratica.intervento.superfici_m2
    rows = [["Voce", "Unita", "Quantita", "Codice prezzario", "Descrizione", "Prezzo unitario EUR", "Stato"]]
    con_prezzo = 0
    for key, label, unit in (("esistente", "Superficie esistente", "m2"), ("ampliamento", "Superficie ampliamento", "m2"), ("recupero_sottotetto", "Superficie recupero sottotetto", "m2"), ("demolizioni_m2", "Demolizioni", "m2"), ("murature_m2", "Murature", "m2"), ("copertura_m2", "Copertura", "m2"), ("impianti", "Impianti", "corpo")):
        quantity = quantities.get(key, "DA COMPLETARE")
        prezzo = _prezzo_prezzario(key)
        if prezzo:
            con_prezzo += 1
            rows.append([label, unit, quantity, prezzo.get("codice", ""), str(prezzo.get("descrizione", ""))[:60], prezzo.get("prezzo_eur", ""), "PREZZO_DA_PREZZARIO - QUANTITA_DA_PROGETTO"])
        else:
            rows.append([label, unit, quantity, "-", "-", "DA COMPLETARE", "VER / VOCE DA ASSOCIARE AL PREZZARIO"])
    rows.append(["Cartiglio", "", "", "", "", "", CARTIGLIO])
    path = out / "CME-computo-metrico.xlsx"
    write_xlsx(path, "Computo", rows)
    stato = "GENERATO_CON_PREZZI_PREZZARIO_DA_COMPLETARE" if con_prezzo else "GENERATO_DA_COMPLETARE"
    _write_report_pdf(out / "CME-computo-metrico.pdf", "Computo metrico estimativo · bozza", [("Voci", str(len(rows) - 2)), ("Prezzi unitari dal prezzario Piemonte", str(con_prezzo)), ("Quantità", "DA COMPLETARE da rilievo/progetto"), ("Stato", CARTIGLIO)])
    return _status(path, stato, ["quantita' e misure dal progetto del tecnico", "voci senza match da associare al prezzario"]) | {"pdf": str(out / "CME-computo-metrico.pdf"), "prezzi_dal_prezzario": con_prezzo}


def genera_aeroilluminazione(pratica: PraticaEdilizia, out: Path) -> dict[str, Any]:
    locali = pratica.intervento.superfici_m2.get("locali")
    missing = ["superficie pavimento e finestratura per ogni locale", "altezze nette"] if not isinstance(locali, list) else []
    payload = {"elaborato": "AEROILLUMINAZIONE", "regola": "rapporto aeroilluminante >= 1/8, altezze da norma locale", "locali": locali or [], "stato": "VER_DA_COMPLETARE", "mancanti": missing, "cartiglio": CARTIGLIO}
    path = out / "VER-aeroilluminazione.json"
    _json(path, payload)
    _write_report_pdf(out / "VER-aeroilluminazione.pdf", "Verifiche igienico-sanitarie · bozza", [("Regola", "Aeroilluminante >= 1/8"), ("Stato", payload["stato"]), ("Mancanti", ", ".join(missing))])
    return _status(path, payload["stato"], missing) | {"pdf": str(out / "VER-aeroilluminazione.pdf")}


def genera_tavole(pratica: PraticaEdilizia, out: Path) -> dict[str, Any]:
    declared = pratica.intervento.superfici_m2.get("rilievo_paths", [])
    refs = [str(Path(item)) for item in declared if Path(item).exists()] if isinstance(declared, list) else []
    dxf_refs = []
    for ref in refs:
        base = Path(ref)
        candidates = [base.with_name(base.stem + "-minimal.dxf"), base.with_suffix(".dxf")]
        dxf_refs.extend(str(candidate) for candidate in candidates if candidate.exists())
    source = dxf_refs[0] if dxf_refs else (refs[0] if refs else None)
    entity_count = None
    source_status = "MANCANTE"
    if source and source.lower().endswith(".dxf"):
        try:
            import ezdxf
            doc = ezdxf.readfile(source)
            entity_count = len(doc.modelspace())
            source_status = "UTILIZZABILE" if entity_count >= 10 else "INSUFFICIENTE"
        except Exception as exc:
            source_status = f"NON_LEGGIBILE: {type(exc).__name__}"
    missing = [] if source_status == "UTILIZZABILE" else ["DWG/DXF 2D completo e leggibile dal motore disegni"]
    stato = "GENERATO_DA_VALIDARE" if source_status == "UTILIZZABILE" else "BLOCCATO_SORGENTE_INSUFFICIENTE"
    payload = {"elaborato": "AR", "versioni": ["stato di fatto", "progetto", "raffronto gialli-rossi"], "scala": "1:100", "sorgenti": refs, "dxf_usato": source, "entita_modelspace": entity_count, "sorgente_stato": source_status, "stato": stato, "mancanti": missing, "cartiglio": CARTIGLIO}
    path = out / "AR-tavole-architettoniche.json"
    _json(path, payload)
    for version in ("stato-di-fatto", "progetto", "raffronto-gialli-rossi"):
        _write_report_pdf(out / f"AR-{version}.pdf", f"AR · {version} · scala 1:100", [("Sorgente", source or "DA COMPLETARE"), ("Entità 2D", str(entity_count or "DA VERIFICARE")), ("Stato", stato), ("Nota", "Tavola non renderizzata finché la sorgente non è leggibile." if stato.startswith("BLOCCATO") else CARTIGLIO)])
    return _status(path, payload["stato"], missing) | {"pdf": str(out / "AR-stato-di-fatto.pdf"), "versioni_pdf": [str(out / f"AR-{version}.pdf") for version in ("stato-di-fatto", "progetto", "raffronto-gialli-rossi")]}


def genera_energia(pratica: PraticaEdilizia, out: Path) -> dict[str, Any]:
    tech = pratica.intervento.dati_tecnici
    area = float(tech.get("superficie_utile_m2", 816.76)); dispersed = float(tech.get("superficie_disperdente_m2", 1729.44)); glazing = dispersed * 0.15; opaque = dispersed - glazing; volume_net = float(tech.get("volume_lordo_m3", 3776.48)) * 0.8
    i_sol = {"N": 100.0, "E": 250.0, "S": 380.0, "W": 250.0}
    ape_result = calculate_ape({"comune": "Torino", "superficie_utile_m2": area, "clima": _clima_torino(), "involucro": [{"nome": "opache progetto", "area_m2": opaque, "U_W_m2K": float(tech.get("U_opache_stato_fatto_W_m2K", 1.19))}, {"nome": "serramenti progetto", "area_m2": glazing, "U_W_m2K": float(tech.get("U_serramenti_progetto_W_m2K", 1.8))}], "portata_ventilazione_m3_h": 0.3 * volume_net, "rendimenti": {"generazione": float(tech.get("rendimento", 0.56)), "regolazione": 1, "emissione": 1, "distribuzione": 1}, "apporti_interni_w": 450, "I_sol_kwh_m2_by_orientation": i_sol, "serramenti": [{"orientamento": o, "area_m2": glazing * share, "g_gl_n": 0.75} for o, share in (("N", .1), ("E", .2), ("S", .5), ("W", .2))], "ponti_termici": []})
    payload = {"elaborato": "ENERGETICO", "stato": "ASSISTENZA_DA_VALIDARE_TERMOTECNICO", "input_reali": tech, "risultato": ape_result["bilancio"], "note": ["U serramenti progetto 1,8 W/m2K applicata; stratigrafie opache e ponti termici del progetto termotecnico restano VER.", "Non è certificazione energetica."], "cartiglio": CARTIGLIO}
    path = out / "ENERGETICO-allegato-ape.json"
    _json(path, payload)
    ep_h = ape_result["bilancio"].get("EP_H_nd_kWh_m2_anno")
    ep_h_label = f"{ep_h:.3f} kWh/m2a" if ep_h is not None else "N/D · EP_NON_CALCOLABILE_VER"
    _write_report_pdf(out / "ENERGETICO-allegato-ape.pdf", "Allegato energetico · assistenza", [("Q_H,nd", f"{ape_result['bilancio']['Q_H_nd_kWh']:.2f} kWh"), ("EP H", ep_h_label), ("Stato", ape_result["stato"])])
    return _status(path, payload["stato"], ["stratigrafie opache progetto", "ponti termici", "validazione termotecnico"]) | {"pdf": str(out / "ENERGETICO-allegato-ape.pdf")}


def genera_relazioni(pratica: PraticaEdilizia, out: Path) -> list[dict[str, Any]]:
    paragraphs = [CARTIGLIO, f"Pratica: {pratica.id}", f"Intervento: {pratica.intervento.descrizione}", "Titolo proposto: SCIA art. 22 DPR 380/2001", "Documento di lavoro predisposto dal software; asseverazione e firma restano del tecnico autore."]
    rel = out / "REL-bozza-relazione-asseverata.docx"
    write_docx(rel, "Bozza relazione asseverata", paragraphs)
    l13 = out / "L13-bozza-accessibilita.docx"
    write_docx(l13, "Bozza accessibilità L. 13/1989", [CARTIGLIO, "Bozza da completare con rilievo, destinazione e soluzioni progettuali.", "Firma del tecnico competente obbligatoria quando applicabile."])
    return [_status(rel, "BOZZA_AUTO_GEN"), _status(l13, "BOZZA_AUTO_GEN")]


def genera_fascicolo(pratica: PraticaEdilizia, out: Path, artifacts: list[dict[str, Any]]) -> dict[str, Any]:
    entries = [{"codice": item.get("codice", Path(item["path"]).stem), "titolo": Path(item["path"]).stem, "formato": Path(item["path"]).suffix.upper().lstrip("."), "stato": item["stato"]} for item in artifacts if item.get("path")]
    index = out / "D8-indice-fascicolo.pdf"
    _preview_index(index, entries)
    payload = {"pratica": pratica.id, "indice": entries, "specialistici": ["STRUTTURALE_NTC", "GEOLOGICA_SISMICA", "RELAZIONE_ACUSTICA", "AMIANTO", "PSC"], "stato": "BOZZA_DA_VALIDARE", "cartiglio": CARTIGLIO}
    path = out / "D8-fascicolo-manifest.json"
    _json(path, payload)
    return _status(path, payload["stato"], ["specialistici firmati", "PDF e DWG reali mancanti"] ) | {"pdf": str(index)}


def genera_auto_gen(pratica: PraticaEdilizia, output_dir: str | Path) -> dict[str, Any]:
    """Esegue la pipeline Fase 2 e restituisce manifest + instradamento."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    FlussoPratica(pratica).genera_regole()
    generated: list[dict[str, Any]] = []
    generated.append(genera_inquadramento(pratica, out))
    generated.append(genera_visura(pratica, out))
    generated.append(genera_computo(pratica, out))
    generated.append(genera_aeroilluminazione(pratica, out))
    generated.append(genera_tavole(pratica, out))
    generated.append(genera_energia(pratica, out))
    generated.extend(genera_relazioni(pratica, out))
    generated.append(genera_fascicolo(pratica, out, generated))
    specialistici = [{"codice": e.codice, "stato": "INSTRADATO_FIRMATARIO", "firmatario": e.firmato_da} for e in pratica.elaborati if e.classificazione == "FIRMATO_DA" and e.codice not in {"REL_ASSEVERATA"}]
    manifest = {"pratica": pratica.id, "cartiglio": CARTIGLIO, "auto_gen": generated, "specialistici_non_generati": specialistici, "real_reference_files": _find_real_reference("AR*.pdf", "UR01*", "*computo*", "*energet*"), "note": "Gli specialistici non vengono generati né firmati dal software."}
    _json(out / "manifest-fase2.json", manifest)
    return manifest
