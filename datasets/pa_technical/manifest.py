from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable

from .schema import ProjectRecord


def write_outputs(projects: Iterable[ProjectRecord], out_dir: str | Path) -> list[ProjectRecord]:
    path = Path(out_dir)
    path.mkdir(parents=True, exist_ok=True)
    records = list(projects)
    for project in records:
        (path / f"{project.id}.json").write_text(json.dumps(project.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    with (path / "manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["id", "ente", "anno", "fonte_url", "discovery_status", "elaborati", "missing_fields"])
        writer.writeheader()
        for p in records:
            writer.writerow({"id": p.id, "ente": p.ente, "anno": p.anno, "fonte_url": p.fonte_url,
                             "discovery_status": p.discovery_status, "elaborati": ";".join(p.elaborati),
                             "missing_fields": ";".join(p.missing_fields)})
    return records
