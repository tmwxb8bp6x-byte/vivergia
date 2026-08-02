from __future__ import annotations

import hashlib
import re
import time
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse
from urllib.request import Request, urlopen

from pypdf import PdfReader

from .classify import classify_document
from .extract import extract_project
from .schema import ProjectRecord

USER_AGENT = "Vivergia-PA-Technical-Dataset-Builder/0.1 (internal research)"


def _safe_filename(url: str) -> str:
    name = Path(unquote(urlparse(url).path)).name or "document.pdf"
    return "".join(char if char.isalnum() or char in ".-_" else "_" for char in name)


def _download(url: str, target: Path, timeout: int = 45) -> tuple[bool, str]:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=timeout) as response:
            data = response.read()
            content_type = response.headers.get_content_type()
        if not data.startswith(b"%PDF") and content_type != "application/pdf":
            return False, f"not_pdf:{content_type}"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return True, f"downloaded:{len(data)}"
    except Exception as exc:  # network errors are reportable per source
        return False, f"{type(exc).__name__}:{exc}"


def _pdf_links(page_url: str, timeout: int = 45) -> list[str]:
    request = Request(page_url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        html = response.read().decode("utf-8", errors="ignore")
    links = re.findall(r"(?:href|src)=[\"']([^\"']+\.pdf(?:\?[^\"']*)?)[\"']", html, re.I)
    return [urljoin(page_url, link) for link in links]


def _text(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def sibling_urls(url: str) -> list[str]:
    parsed = urlparse(url)
    path = unquote(parsed.path)
    name = Path(path).name
    stem = Path(name).stem
    variants: list[str] = []
    if stem.startswith("A") or stem.startswith("B") or stem.startswith("C"):
        for prefix in "ABCD":
            variants.append(prefix + stem[1:] + ".pdf")
    if stem.startswith("R") and len(stem) > 1 and stem[1].isdigit():
        number = int(stem[1])
        for candidate in (number - 1, number + 1, number + 2):
            if candidate >= 0:
                variants.append(f"R{candidate}{stem[2:]}.pdf")
    if "E-R." in stem:
        for number in (20, 22, 23):
            variants.append(stem.replace(stem.split("E-R.", 1)[1].split("-", 1)[0], str(number), 1) + ".pdf")
    result: list[str] = []
    for candidate in variants:
        candidate_url = urljoin(url, candidate)
        if candidate_url != url and candidate_url not in result:
            result.append(candidate_url)
    return result[:5]


def ingest_url(url: str, out_dir: str | Path, index: int, delay_seconds: float = 1.0,
               try_siblings: bool = True) -> ProjectRecord:
    root = Path(out_dir) / f"{index:02d}-{hashlib.sha1(url.encode()).hexdigest()[:8]}"
    primary = root / _safe_filename(url)
    ok, status = _download(url, primary)
    project = ProjectRecord(id=root.name, fonte_url=url, discovery_status="download_failed")
    if not ok and status.startswith("not_pdf"):
        try:
            page_pdfs = _pdf_links(url)
        except Exception:
            page_pdfs = []
        for linked_pdf in page_pdfs[:3]:
            ok, status = _download(linked_pdf, primary)
            if ok:
                url = linked_pdf
                break
    if not ok:
        project.missing_fields = ["pdf", "technical_fields"]
        project.extraction_confidence = {"pdf": status}
        return project
    documents = [{"filename": primary.name, "text": _text(primary)}]
    attachment_urls = [url]
    if try_siblings:
        for sibling in sibling_urls(url):
            time.sleep(max(0.0, delay_seconds))
            sibling_path = root / _safe_filename(sibling)
            sibling_ok, _ = _download(sibling, sibling_path)
            if sibling_ok:
                attachment_urls.append(sibling)
                documents.append({"filename": sibling_path.name, "text": _text(sibling_path)})
    project = extract_project(project, documents)
    project.attachment_urls = attachment_urls
    project.doc_paths = [str(Path("storage/pa_dataset/pdf-pass") / root.name / item["filename"]) for item in documents]
    project.discovery_status = "complete" if "relazione_tecnica" in project.elaborati and len(project.elaborati) > 1 else "primary_downloaded"
    return project
