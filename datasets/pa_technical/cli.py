from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .extract import extract_project
from .manifest import write_outputs
from .ocds import CPV_DEFAULT, filter_tenders, load_releases
from .pdf_ingest import ingest_url
from .schema import ProjectRecord


def _project(tender) -> ProjectRecord:
    safe_id = tender.ocid.replace("/", "-")
    return ProjectRecord(id=safe_id, ente=tender.ente, anno=tender.anno, fonte_url=tender.fonte_url,
                         cig=tender.cig, oggetto=tender.oggetto, importo_eur=tender.importo_eur,
                         discovery_status=tender.attachment_status)


def first_pass(args: argparse.Namespace) -> int:
    tenders = []
    for source in args.source:
        remaining = max(0, args.limit - len(tenders))
        if not remaining:
            break
        tenders.extend(filter_tenders(load_releases(source), args.cpv, remaining, args.source_url, source))
    projects: list[ProjectRecord] = []
    for tender in tenders[:args.verify]:
        project = _project(tender)
        project.discovery_status = "not_verified"
        project.missing_fields = ["technical_attachments"]
        project.extraction_confidence = {"technical_attachments": "not_verified"}
        projects.append(extract_project(project, []))
    output = write_outputs(projects, args.out)
    report = {
        "cpv": args.cpv,
        "source": args.source,
        "candidate_tenders": len(tenders),
        "inspected": len(output),
        "official_attachment_pages_verified": sum(p.discovery_status == "verified" for p in output),
        "complete_technical_packages_verified": sum(p.discovery_status == "complete" for p in output),
        "hit_rate_definition": "verified official technical attachment page / inspected tenders",
        "status": "GATE_NOT_PASSED" if len(output) < args.verify or not all(p.discovery_status == "complete" for p in output) else "GATE_PASSED",
        "note": "OCDS metadata alone does not prove that technical attachments are publicly exposed; verify each official procurement page before download.",
    }
    Path(args.out, "first_pass_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    for project in output:
        print(json.dumps(project.to_dict(), ensure_ascii=False))
    return 0


def pdf_pass(args: argparse.Namespace) -> int:
    urls = []
    for line in Path(args.urls).read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            urls.extend(re.findall(r"https?://[^\s)]+", line))
    projects = []
    for index, url in enumerate(urls, 1):
        try:
            projects.append(ingest_url(url, args.out, index, args.delay))
        except Exception as exc:
            projects.append(ProjectRecord(id=f"{index:02d}-failed", fonte_url=url,
                                          discovery_status="extraction_failed",
                                          missing_fields=["technical_fields"],
                                          extraction_confidence={"error": f"{type(exc).__name__}: {exc}"}))
    output = write_outputs(projects, args.out)
    report = {"source": "explicit_pdf_url_list", "requested": len(urls), "processed": len(output),
              "downloaded": sum(p.discovery_status != "download_failed" for p in output),
              "with_sibling_elaborati": sum(p.discovery_status == "complete" for p in output),
              "results": [{"id": p.id, "url": p.fonte_url, "status": p.discovery_status,
                           "elaborati": p.elaborati, "populated": {"potenza_kWp": p.potenza_kWp,
                           "n_moduli": p.n_moduli, "wp_modulo": p.wp_modulo, "inverter": p.inverter.to_dict() if hasattr(p.inverter, "to_dict") else p.inverter.__dict__,
                           "n_inverter": p.n_inverter, "n_stringhe": p.n_stringhe, "protezioni": p.protezioni.__dict__,
                           "cadute_v_pct": p.cadute_v_pct, "norme": p.norme, "decreti_legislativi": p.decreti_legislativi},
                           "sibling_urls": p.attachment_urls[1:]} for p in output]}
    Path(args.out, "pdf_pass_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Focused public technical dataset builder")
    sub = parser.add_subparsers(dest="command", required=True)
    first = sub.add_parser("first-pass")
    first.add_argument("--source", required=True, nargs="+", help="one or more local OCDS JSON bulk files")
    first.add_argument("--cpv", default=CPV_DEFAULT)
    first.add_argument("--source-url", default="https://dati.anticorruzione.it/opendata/ocds_it")
    first.add_argument("--limit", type=int, default=50)
    first.add_argument("--verify", type=int, default=5)
    first.add_argument("--out", default="storage/pa_dataset/first-pass")
    first.set_defaults(func=first_pass)
    pdf = sub.add_parser("pdf-pass")
    pdf.add_argument("--urls", required=True, help="newline-delimited PDF/page URLs")
    pdf.add_argument("--out", default="storage/pa_dataset/pdf-pass")
    pdf.add_argument("--delay", type=float, default=1.0)
    pdf.set_defaults(func=pdf_pass)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
