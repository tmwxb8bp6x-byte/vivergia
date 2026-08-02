"""Staging locale isolato: espone esclusivamente commesse sintetiche."""
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from .full_flow import generate_synthetic_cases, run_flow
from catalogo_prodotti.demo_commessa import build_catalog_demo

app = FastAPI(title="Vivergia Staging Sintetico", version="0.1.0")
CASES = {case.code: case for case in generate_synthetic_cases(12, 20260802)[:3]}


@app.get("/health")
def health() -> dict[str, object]:
    return {"status": "ok", "environment": "staging", "synthetic_only": True}


@app.get("/api/staging/cases")
def cases() -> list[dict[str, object]]:
    return [{"id": case.code, "kwp": case.kwp, "fasi": case.fasi, "connessione": case.connessione, "accumulo": case.accumulo, "tetto": case.roof, "zona": case.zone["name"], "cartiglio": "bozza DA VALIDARE PERITO"} for case in CASES.values()]


@app.get("/api/staging/flow/{case_id}")
def flow(case_id: str) -> dict[str, object]:
    case = CASES.get(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Caso sintetico non trovato")
    return run_flow(case)


@app.get("/api/staging/catalog-demo")
def catalog_demo() -> dict[str, object]:
    return build_catalog_demo()


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """<!doctype html><html lang='it'><meta charset='utf-8'><title>Vivergia Staging</title>
<style>body{font:15px Arial;max-width:1000px;margin:40px auto;color:#17323b}li{margin:12px 0}code{background:#eef3f5;padding:3px}</style>
<h1>Vivergia · Staging sintetico</h1><p><strong>bozza DA VALIDARE PERITO</strong> · nessun dato reale online.</p>
<div id='app'>Caricamento casi...</div><script>
fetch('/api/staging/cases').then(r=>r.json()).then(cases=>{document.querySelector('#app').innerHTML='<ul>'+cases.map(c=>`<li><a href='/api/staging/flow/${c.id}'>${c.id}</a> · ${c.kwp} kWp · ${c.fasi} · ${c.connessione} · accumulo ${c.accumulo?'si':'no'} · ${c.tetto}</li>`).join('')+'</ul>'})
</script></html>"""
