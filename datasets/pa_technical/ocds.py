from __future__ import annotations

import json
import re
import time
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any
from urllib import robotparser
from urllib.request import Request, urlopen

from .schema import TenderRecord

CPV_DEFAULT = "09331200"
USER_AGENT = "Vivergia-PA-Technical-Dataset-Builder/0.1 (internal research)"


def _cpv(value: Any) -> str:
    return re.sub(r"[^0-9]", "", str(value or ""))[:8]


def _iter_items(release: dict[str, Any]) -> Iterator[dict[str, Any]]:
    tender = release.get("tender") or {}
    yield from (item for item in tender.get("items") or [] if isinstance(item, dict))
    for key in ("classification",):
        if isinstance(tender.get(key), dict):
            yield tender


def release_cpvs(release: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    for item in _iter_items(release):
        classification = item.get("classification") or {}
        value = classification.get("id") if isinstance(classification, dict) else classification
        if value:
            ids.append(_cpv(value))
    return sorted(set(ids))


def _year(value: Any) -> int | None:
    match = re.search(r"(19|20)\d{2}", str(value or ""))
    return int(match.group()) if match else None


def normalize_release(release: dict[str, Any], source_url: str, source_file: str | None = None) -> TenderRecord:
    tender = release.get("tender") or {}
    buyer = release.get("buyer") or {}
    ocid = str(release.get("ocid") or release.get("id") or "unknown")
    value = tender.get("value") or {}
    return TenderRecord(
        ocid=ocid,
        cig=(str(release.get("id")) if release.get("id") else None),
        ente=buyer.get("name"),
        buyer_id=buyer.get("id"),
        oggetto=tender.get("description") or tender.get("title"),
        importo_eur=value.get("amount"),
        anno=_year(release.get("date") or tender.get("tenderPeriod", {}).get("endDate")),
        fonte_url=source_url,
        cpv=release_cpvs(release),
        source_file=source_file,
    )


def load_releases(path: str | Path) -> Iterable[dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, list):
        yield from (item for item in data if isinstance(item, dict))
    elif isinstance(data, dict):
        releases = data.get("releases") or data.get("records") or data.get("data") or []
        if isinstance(releases, dict):
            releases = releases.values()
        yield from (item for item in releases if isinstance(item, dict))


def filter_tenders(releases: Iterable[dict[str, Any]], cpv: str = CPV_DEFAULT, limit: int = 50,
                   source_url: str = "", source_file: str | None = None) -> list[TenderRecord]:
    wanted = _cpv(cpv)
    result: list[TenderRecord] = []
    for release in releases:
        if wanted not in release_cpvs(release):
            continue
        result.append(normalize_release(release, source_url, source_file))
        if len(result) >= limit:
            break
    return result


def fetch_json(url: str, delay_seconds: float = 1.0, timeout: int = 60) -> Any:
    parsed = Request(url, headers={"User-Agent": USER_AGENT})
    host = url.split("/", 3)[2]
    robots = robotparser.RobotFileParser(f"https://{host}/robots.txt")
    try:
        robots.read()
        if not robots.can_fetch(USER_AGENT, url):
            raise PermissionError(f"robots.txt disallows {url}")
    except OSError:
        pass
    time.sleep(max(0.0, delay_seconds))
    with urlopen(parsed, timeout=timeout) as response:
        return json.load(response)
