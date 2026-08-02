"""Catalogo tecnico parametrico per componenti FV."""

from .parser import ParseResult, parse_datasheet_text
from .schema import create_catalog, upsert_product

__all__ = ["ParseResult", "create_catalog", "parse_datasheet_text", "upsert_product"]
