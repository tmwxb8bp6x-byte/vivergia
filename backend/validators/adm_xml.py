from io import BytesIO
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable, Union

import xmlschema


SCHEMA_DIR = Path(__file__).resolve().parents[1] / "schema"
ENERGIA_ELETTRICA_2021_XSD = SCHEMA_DIR / "EnergiaElettrica_2021.xsd"
XSD_CORRENTE = ENERGIA_ELETTRICA_2021_XSD

XmlSource = Union[str, Path, bytes]


def _source(source: XmlSource):
    if isinstance(source, bytes):
        return BytesIO(source)
    return str(source)


@lru_cache(maxsize=4)
def load_energia_elettrica_schema(schema_path: Path = XSD_CORRENTE) -> xmlschema.XMLSchema:
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema ADM non trovato: {schema_path}")
    return xmlschema.XMLSchema(str(schema_path))


def iter_energia_elettrica_errors(
    source: XmlSource,
    schema_path: Path = XSD_CORRENTE,
) -> Iterable[Any]:
    schema = load_energia_elettrica_schema(schema_path)
    return schema.iter_errors(_source(source))


def validate_energia_elettrica_xml(
    source: XmlSource,
    schema_path: Path = XSD_CORRENTE,
) -> None:
    schema = load_energia_elettrica_schema(schema_path)
    schema.validate(_source(source))


def is_energia_elettrica_xml_valid(
    source: XmlSource,
    schema_path: Path = XSD_CORRENTE,
) -> bool:
    schema = load_energia_elettrica_schema(schema_path)
    return schema.is_valid(_source(source))
