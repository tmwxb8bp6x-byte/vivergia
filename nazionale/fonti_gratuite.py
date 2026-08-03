"""Strato dati nazionale gratuito e versionato.

I connettori sono read-only. Ogni valore importato porta provenance; quando la
fonte non identifica il dato, il risultato resta VER.
"""
from __future__ import annotations

import csv
import json
import re
import sqlite3
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
CATALOG_DB = ROOT / "storage" / "catalogo_prodotti_70k.sqlite"


@dataclass(frozen=True)
class Provenance:
    fonte_url: str
    atto: str | None
    ambito: str
    anno: int | None
    versione: str | None
    data_ingest: str
    stato: str = "OK"

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def provenance(fonte_url: str, *, atto: str | None, ambito: str,
               anno: int | None, versione: str | None, stato: str = "OK") -> Provenance:
    return Provenance(fonte_url, atto, ambito, anno, versione,
                      date.today().isoformat(), stato)


NATIONAL_SERVICES: dict[str, dict[str, Any]] = {
    "catasto_ade": {
        "ente": "Agenzia delle Entrate",
        "wms": "https://wms.cartografia.agenziaentrate.gov.it/inspire/wms/ows01.php",
        "wfs": "https://wfs.cartografia.agenziaentrate.gov.it/inspire/wfs/ows01.php",
        "scope": "Italia", "layers": ["CP.CadastralParcel", "CP.CadastralZoning"],
        "stato": "CONFIGURATO_READ_ONLY",
    },
    "sitap_mic": {
        "ente": "MiC SITAP / Vincoli in Rete",
        "discovery": "https://sitap.cultura.gov.it/", "wms": None,
        "scope": "Italia", "layers": ["paesaggistici", "architettonici", "archeologici"],
        "stato": "VER_ENDPOINT_WMS_DA_CONFERMARE",
    },
    "idrogeo_ispra": {
        "ente": "ISPRA IdroGeo",
        "wms": "https://sdi.isprambiente.it/geoserver/ows", "scope": "Italia",
        "layers": ["dissesto", "frane", "alluvioni", "PAI"],
        "stato": "ENDPOINT_DA_VALIDARE_CON_CAPABILITIES",
    },
    "sismica_ingv_dpc": {
        "ente": "INGV / Dipartimento Protezione Civile",
        "rest": "https://sgi2.isprambiente.it/arcgis/rest/services/servizi/sismicita/MapServer/4",
        "discovery": "https://rischi.protezionecivile.gov.it/it/approfondimento/classificazione-sismica/",
        "scope": "Italia", "field": "C_2003", "stato": "CONFIGURATO_READ_ONLY",
    },
}


def national_cadastre_manifest() -> dict[str, Any]:
    return {
        "servizio": NATIONAL_SERVICES["catasto_ade"],
        "provenienza": provenance("https://www.dati.gov.it/", atto=None,
            ambito="Italia", anno=None, versione="INSPIRE WMS/WFS",
            stato="CONFIGURATO_READ_ONLY").as_dict(),
        "nota": "La visura nominativa resta su SISTER/SPID del professionista.",
    }


def national_particle_checks(particles: Iterable[dict[str, Any]]) -> dict[str, Any]:
    rows = [{**particle, "stato": "VER_QUERY_WMS_WFS_DA_ESEGUIRE",
             "fonte": national_cadastre_manifest()} for particle in particles]
    return {"scope": "Italia", "n": len(rows),
            "regioni": sorted({x.get("regione") for x in rows if x.get("regione")}),
            "particelle": rows}


def national_capabilities_manifest() -> dict[str, Any]:
    return {"data_ingest": date.today().isoformat(), "servizi": NATIONAL_SERVICES,
            "nota": "SITAP endpoint WMS non assunto senza riscontro; IdroGeo va confermato dal GetCapabilities."}


def fetch_national_capabilities(output_dir: str | Path) -> dict[str, Any]:
    """Salva localmente le capabilities dei WMS nazionali disponibili."""
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    result = national_capabilities_manifest()
    for name, service in NATIONAL_SERVICES.items():
        endpoint = service.get("wms")
        item = {"servizio": name, "endpoint": endpoint, "stato": service.get("stato"),
                "fonte_url": service.get("discovery") or endpoint}
        if endpoint:
            url = endpoint + ("&" if "?" in endpoint else "?") + urllib.parse.urlencode({"service": "WMS", "version": "1.3.0", "request": "GetCapabilities"})
            item["capabilities_url"] = url
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "Vivergia-national-data/1.0"})
                with urllib.request.urlopen(request, timeout=30) as response:
                    body = response.read()
                (out / f"{name}-GetCapabilities.xml").write_bytes(body)
                item["stato"] = "OK"
                item["xml"] = str(out / f"{name}-GetCapabilities.xml")
            except Exception as exc:
                item["stato"] = "VER_FETCH_FALLITA"
                item["errore"] = f"{type(exc).__name__}: {exc}"
        else:
            item["stato"] = "VER_ENDPOINT_WMS_DA_CONFERMARE"
        (out / f"{name}.json").write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8")
        result.setdefault("verifiche", []).append(item)
    (out / "manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def query_seismic_zone(lon: float, lat: float, *, timeout: int = 30) -> dict[str, Any]:
    service = NATIONAL_SERVICES["sismica_ingv_dpc"]
    params = {"where": "1=1", "geometry": json.dumps({"x": lon, "y": lat}),
              "geometryType": "esriGeometryPoint", "inSR": 4326,
              "spatialRel": "esriSpatialRelIntersects", "outFields": "COMUNE,C_2003",
              "returnGeometry": "false", "f": "json"}
    url = service["rest"] + "/query?" + urllib.parse.urlencode(params)
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Vivergia-national-data/1.0"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read())
        features = payload.get("features", [])
        if not features:
            return {"stato": "VER_NON_IDENTIFICATA", "url": url}
        attrs = features[0].get("attributes", {})
        return {"stato": "OK", "zona": attrs.get("C_2003"), "comune": attrs.get("COMUNE"), "url": url,
                "provenienza": provenance(service["discovery"],
                    atto="OPCM 3274/2003; aggiornamento regionale", ambito="Italia",
                    anno=2025, versione="maggio 2025").as_dict()}
    except Exception as exc:
        return {"stato": "VER_FETCH_FALLITA", "url": url,
                "errore": f"{type(exc).__name__}: {exc}"}


def _norm(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def ingest_cec_modules(db_path: str | Path = CATALOG_DB) -> dict[str, Any]:
    """Importa CECMod bundled in pvlib e registra provenance per campo."""
    from pvlib.pvsystem import retrieve_sam
    import pvlib
    frame = retrieve_sam("CECMod")
    path = Path(db_path); path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("""CREATE TABLE IF NOT EXISTS moduli (
        nome TEXT PRIMARY KEY, tecnologia TEXT, Pmax_W REAL, Vmp_V REAL,
        Imp_A REAL, Voc_V REAL, Isc_A REAL, alpha_sc REAL, beta_oc REAL,
        gamma_r REAL, celle_Ns INTEGER, bifacciale INTEGER)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS field_provenance (
        entity TEXT NOT NULL, entity_key TEXT NOT NULL, field TEXT NOT NULL,
        fonte_url TEXT NOT NULL, atto TEXT, ambito TEXT NOT NULL, anno INTEGER,
        versione TEXT, data_ingest TEXT NOT NULL, stato TEXT NOT NULL,
        PRIMARY KEY(entity, entity_key, field))""")
    source = provenance("https://github.com/pvlib/pvlib-python/tree/main/pvlib/data",
        atto="CEC PV module database", ambito="CEC / catalogo internazionale",
        anno=date.today().year, versione=f"pvlib {pvlib.__version__}")
    fields = {"Pmax_W": "p_mp", "Voc_V": "V_oc", "Isc_A": "I_sc", "Vmp_V": "V_mp",
              "Imp_A": "I_mp", "alpha_sc": "alpha_sc", "beta_oc": "beta_oc",
              "gamma_r": "gamma_r", "celle_Ns": "N_s"}
    catalog_has_all = conn.execute("SELECT count(*) FROM moduli").fetchone()[0] >= len(frame.columns)
    provenance_rows = []
    for name, row in frame.items():
        values = {column: (float(row[key]) if key in row and row[key] == row[key] else None)
                  for column, key in fields.items()}
        values["tecnologia"] = str(row.get("Technology") or "")
        values["bifacciale"] = 1 if str(row.get("Bifacial") or "").lower() in {"yes", "true", "1"} else 0
        if catalog_has_all:
            pass
        elif conn.execute("SELECT 1 FROM moduli WHERE nome=?", (str(name),)).fetchone():
            for column, value in values.items():
                if column in {"tecnologia", "Pmax_W", "Vmp_V", "Imp_A", "Voc_V", "Isc_A", "alpha_sc", "beta_oc", "gamma_r", "celle_Ns", "bifacciale"} and value is not None:
                    conn.execute(f"UPDATE moduli SET {column}=? WHERE nome=?", (value, str(name)))
        else:
            conn.execute("INSERT OR IGNORE INTO moduli(nome,tecnologia,Pmax_W,Vmp_V,Imp_A,Voc_V,Isc_A,alpha_sc,beta_oc,gamma_r,celle_Ns,bifacciale) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (str(name), values["tecnologia"], values["Pmax_W"], values["Vmp_V"], values["Imp_A"], values["Voc_V"], values["Isc_A"], values["alpha_sc"], values["beta_oc"], values["gamma_r"], values["celle_Ns"], values["bifacciale"]))
        for column in fields:
            value = values[column]
            provenance_rows.append(("modulo", str(name), column, source.fonte_url, source.atto, source.ambito, source.anno, source.versione, source.data_ingest, "OK" if value is not None else "VER_NON_PRESENTE_CEC"))
        provenance_rows.append(("modulo", str(name), "peso_kg", source.fonte_url, "CEC non pubblica peso", "CEC / catalogo internazionale", source.anno, source.versione, source.data_ingest, "VER"))
    conn.executemany("INSERT OR REPLACE INTO field_provenance VALUES(?,?,?,?,?,?,?,?,?,?)", provenance_rows)
    conn.commit()
    count = conn.execute("SELECT count(*) FROM moduli").fetchone()[0]
    prov = conn.execute("SELECT count(*) FROM field_provenance WHERE entity='modulo'").fetchone()[0]
    conn.close()
    return {"cec_records": len(frame.columns), "catalog_records": count,
            "field_provenance_rows": prov, "peso": "VER", "fonte": source.as_dict()}


def create_regional_price_db(db_path: str | Path) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("""CREATE TABLE IF NOT EXISTS prezzario_regionale (
      id INTEGER PRIMARY KEY, codice_canonico TEXT, codice_regionale TEXT NOT NULL,
      descrizione TEXT NOT NULL, um TEXT, prezzo REAL, quota_manodopera REAL,
      oneri_sicurezza REAL, capitolo TEXT, regione TEXT NOT NULL, anno INTEGER,
      atto TEXT, fonte_url TEXT NOT NULL, data_ingest TEXT NOT NULL, versione TEXT,
      stato TEXT NOT NULL)""")
    conn.commit(); conn.close()


def ingest_puglia_csv(csv_path: str | Path, db_path: str | Path, *, source_url: str,
                      atto: str = "DGR Puglia n. 1022 del 22/07/2025",
                      versione: str = "2025") -> dict[str, Any]:
    """Ingest CSV Puglia nel formato canonico con scope regionale obbligatorio."""
    db = Path(db_path); db.parent.mkdir(parents=True, exist_ok=True); create_regional_price_db(db)
    source = provenance(source_url, atto=atto, ambito="Puglia", anno=2025, versione=versione)
    conn = sqlite3.connect(db); count = 0
    with Path(csv_path).open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            lower = {_norm(k): v for k, v in row.items()}
            def pick(*names: str) -> str | None:
                for name in names:
                    value = lower.get(_norm(name))
                    if value not in (None, ""): return value
                return None
            code, desc = pick("codice", "codice regionale", "codice voce"), pick("descrizione", "voce")
            if not code or not desc: continue
            def number(*names: str) -> float | None:
                value = pick(*names)
                if value is None: return None
                try: return float(str(value).replace(".", "").replace(",", "."))
                except ValueError: return None
            conn.execute("INSERT INTO prezzario_regionale(codice_canonico,codice_regionale,descrizione,um,prezzo,quota_manodopera,oneri_sicurezza,capitolo,regione,anno,atto,fonte_url,data_ingest,versione,stato) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (code, code, desc, pick("um", "unità di misura"), number("prezzo", "prezzo euro"), number("quota manodopera", "% manodopera"), number("oneri sicurezza"), pick("capitolo", "categoria"), "Puglia", 2025, atto, source_url, source.data_ingest, versione, "OK")); count += 1
    conn.commit(); conn.close()
    return {"regione": "Puglia", "anno": 2025, "rows": count, "db": str(db),
            "provenienza": source.as_dict(), "scope_guard": "prezzo applicabile solo a cantieri Puglia"}


def ingest_omi_csv(csv_path: str | Path, db_path: str | Path,
                   *, source_url: str = "https://www.agenziaentrate.gov.it/portale/web/guest/quotazioni-immobiliari") -> dict[str, Any]:
    """Ingestisce il file OMI fornito dall'utente; il download non e' automatico."""
    db = Path(db_path); db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db)
    conn.execute("""CREATE TABLE IF NOT EXISTS omi_quotazioni (
      id INTEGER PRIMARY KEY, zona_omi TEXT, comune TEXT, provincia TEXT,
      tipologia TEXT, stato TEXT, prezzo_min REAL, prezzo_max REAL, semestre TEXT,
      geometry_wkt TEXT, fonte_url TEXT NOT NULL, anno INTEGER, versione TEXT,
      data_ingest TEXT NOT NULL, stato_provenienza TEXT NOT NULL)""")
    source = provenance(source_url, atto=None, ambito="Italia", anno=None,
                        versione="file OMI fornito dall'utente", stato="VER_FILE_DA_FORNIRE")
    count = 0
    with Path(csv_path).open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            conn.execute("INSERT INTO omi_quotazioni(zona_omi,comune,provincia,tipologia,stato,prezzo_min,prezzo_max,semestre,geometry_wkt,fonte_url,anno,versione,data_ingest,stato_provenienza) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (row.get("zona_omi"), row.get("comune"), row.get("provincia"), row.get("tipologia"), row.get("stato"), row.get("prezzo_min"), row.get("prezzo_max"), row.get("semestre"), row.get("geometry_wkt"), source.fonte_url, source.anno, source.versione, source.data_ingest, "OK"))
            count += 1
    conn.commit(); conn.close()
    return {"rows": count, "provenienza": source.as_dict(), "match_particella": "VER_GEOMETRIA_OMI_DA_ASSOCIARE"}


def match_omi_zone(db_path: str | Path, *, lon: float, lat: float) -> dict[str, Any]:
    """Match puntuale WKT; senza geometria OMI restituisce VER, mai un prezzo."""
    try:
        from shapely import wkt
        from shapely.geometry import Point
    except ImportError:
        return {"stato": "VER_DIPENDENZA_GEOMETRICA_MANCANTE"}
    conn = sqlite3.connect(db_path); rows = conn.execute("SELECT id,zona_omi,comune,geometry_wkt FROM omi_quotazioni WHERE geometry_wkt IS NOT NULL").fetchall(); conn.close()
    point = Point(lon, lat)
    for row in rows:
        try:
            if wkt.loads(row[3]).covers(point):
                return {"stato": "OK", "id": row[0], "zona_omi": row[1], "comune": row[2]}
        except Exception:
            continue
    return {"stato": "VER_ZONA_OMI_NON_IDENTIFICATA", "query": {"lon": lon, "lat": lat}}
