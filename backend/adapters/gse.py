"""GSE Area Clienti adapter: portale/agente, senza automazione esterna."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from .indogana import DichiarazioneMeta, EsitoTrasmissione, PacchettoInvio, StatoTrasmissione
from ..gse_benchmark import reconcile_rid_input


GSE_RID = "GSE_RID"
GSE_CACER = "GSE_CACER"
GSE_SSP = "GSE_SSP"


class GsePortaleAdapter:
    """Prepares a portal dossier; browser/agent access is intentionally absent."""

    def __init__(self, tipo_pratica: str = GSE_RID, benchmark_ref: str | None = None, benchmark: dict | None = None, input_case: dict | None = None) -> None:
        if tipo_pratica not in {GSE_RID, GSE_CACER, GSE_SSP}:
            raise ValueError(f"Tipo pratica GSE non supportato: {tipo_pratica}")
        self.tipo_pratica = tipo_pratica
        self.benchmark_ref = benchmark_ref
        self.benchmark = benchmark
        self.input_case = input_case

    def prepara_pacchetto(self, pdf: bytes, xml: bytes, meta: DichiarazioneMeta) -> PacchettoInvio:
        base = f"vivergia-gse-{meta.dichiarazione_id}-{self.tipo_pratica.lower()}"
        pdf_name = f"{base}.pdf"
        data_name = f"{base}.json"
        manifest = {
            "dichiarazione_id": meta.dichiarazione_id,
            "tipo_pratica": self.tipo_pratica,
            "ente": "GSE",
            "canale": "AREA_CLIENTI_GSE_PORTALE_AGENTE",
            "benchmark_riferimento": self.benchmark_ref,
            "benchmark_stato": "DA_VERIFICARE" if self.benchmark_ref else "NON_PRESENTE",
            "trasmissione_automatica": False,
            "accesso_portale": "NON_CONFIGURATO",
            "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana",
            "watermark": "BOZZA DA VALIDARE - il software non firma",
            "creato_il": datetime.now(timezone.utc).isoformat(),
            "files": [pdf_name, data_name, "ISTRUZIONI_AREA_CLIENTI_GSE.txt"],
        }
        if self.benchmark and self.input_case:
            manifest["riconciliazione_benchmark"] = reconcile_rid_input(self.input_case, self.benchmark)
        else:
            manifest["riconciliazione_benchmark"] = {"stato": "DA_VALIDARE", "nota": "Benchmark/input reale non forniti al connettore."}
        data = {
            "tipo_pratica": self.tipo_pratica,
            "stato": "BOZZA_DA_VALIDARE",
            "dichiarazione_id": meta.dichiarazione_id,
            "nota": "Campi GSE da completare e confermare nel fascicolo professionale.",
        }
        instructions = (
            "VIVERGIA - PACCHETTO GSE AREA CLIENTI\n\n"
            "Il software prepara il fascicolo ma non accede al portale GSE, non firma e non invia.\n"
            "Il delegato autorizzato deve rivedere i dati, accedere all'Area Clienti GSE e depositare.\n"
        )
        buffer = BytesIO()
        with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
            archive.writestr(pdf_name, pdf)
            archive.writestr(data_name, json.dumps(data, ensure_ascii=False, indent=2))
            archive.writestr("ISTRUZIONI_AREA_CLIENTI_GSE.txt", instructions)
            archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        return PacchettoInvio(f"{base}.zip", "application/zip", buffer.getvalue(), manifest)

    def trasmetti(self, xml: bytes, meta: DichiarazioneMeta) -> EsitoTrasmissione:
        return EsitoTrasmissione(
            "GSE_PORTALE_STUB_NON_CONFIGURATO",
            "Invio GSE non eseguito: Area Clienti/accesso agente non configurati; nessuna chiamata esterna.",
            trasmesso=False,
            pacchetto_filename=f"vivergia-gse-{meta.dichiarazione_id}-{self.tipo_pratica.lower()}.zip",
        )

    def stato(self, id_trasmissione: str) -> StatoTrasmissione:
        return StatoTrasmissione("GSE_PORTALE_MANUALE", "Esito da acquisire manualmente dal portale GSE.")
