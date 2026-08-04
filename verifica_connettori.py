"""Verifica live dei connettori regionali e del catasto nazionale."""
from __future__ import annotations

import json
import ssl
import urllib.request
import xml.etree.ElementTree as ET


UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
ENDPOINTS = {
    "PIEMONTE (BDTRE/ortofoto)": "https://geomap.reteunitaria.piemonte.it/mapproxy/service?service=WMS&version=1.3.0&request=GetCapabilities",
    "PIEMONTE (PPR vincoli/ARPA)": "https://webgis.arpa.piemonte.it/server/services/pianificazione/PPR_Tavola_P2_webmap_WMS/MapServer/WMSServer?request=GetCapabilities&service=WMS",
    "LIGURIA (GeoServer M56)": "https://geoservizi.regione.liguria.it/geoserver/M56/wms?service=WMS&version=1.3.0&request=GetCapabilities",
    "LOMBARDIA (ArcGIS servizirl)": "https://www.cartografia.servizirl.it/arcgis/services/wms/DTM5_RL_wms/MapServer/WMSServer?request=GetCapabilities&service=WMS",
    "VENETO (GeoServer IDT-RV)": "https://idt2-geoserver.regione.veneto.it/geoserver/ows?service=WMS&version=1.3.0&request=GetCapabilities",
    "TOSCANA (Geoscopio CTR)": "https://www502.regione.toscana.it/ows_ctr/com.rt.wms.RTmap/ows?map=owsctr&service=WMS&version=1.3.0&request=GetCapabilities",
    "TOSCANA (morfologia DSM 1m)": "https://www502.regione.toscana.it/wmsraster/com.rt.wms.RTmap/wms?map=wmsmorfologia&service=WMS&version=1.3.0&request=GetCapabilities",
    "LAZIO (GeoServer OWS)": "https://geoportale.regione.lazio.it/geoserver/ows?service=WMS&version=1.3.0&request=GetCapabilities",
    "NAZIONALE Catasto AdE": "https://wms.cartografia.agenziaentrate.gov.it/inspire/wms/ows01.php?service=WMS&version=1.3.0&request=GetCapabilities",
}


def _layers(body: bytes) -> list[str]:
    root = ET.fromstring(body)
    return [child.text for layer in root.iter() if layer.tag.rsplit("}", 1)[-1] == "Layer" for child in layer if child.tag.rsplit("}", 1)[-1] == "Name" and child.text]


def main() -> None:
    report = {}
    print(f"{'CONNETTORE':32s} {'STATO':16s} LAYER")
    print("-" * 70)
    for name, url in ENDPOINTS.items():
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            layers = _layers(urllib.request.urlopen(request, timeout=40, context=CTX).read())
            status = "OK_RISPONDE" if layers else "OK_MA_0_LAYER"
            report[name] = {"stato": status, "layer": len(layers)}
            print(f"{name:32s} {status:16s} {len(layers):5d}")
        except Exception as exc:
            status = "VER_" + type(exc).__name__
            report[name] = {"stato": status, "layer": None}
            print(f"{name:32s} {status:16s}   --")
    print("-" * 70)
    print(f"RISPONDONO CON LAYER REALI: {sum(item['stato'].startswith('OK') for item in report.values())}/{len(report)}")
    with open("verifica_connettori_report.json", "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
