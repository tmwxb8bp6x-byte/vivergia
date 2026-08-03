"""Motore CER/autoconsumo diffuso Vivergia."""

from .modello import CERConfig, CERMember, CERPlant, CERPOD, CERSubject
from .motore import (
    build_cer_package,
    calculate_incentives,
    calculate_shared_energy,
    allocate_shared_energy,
    check_eligibility,
    check_primary_cabin,
    regole_m6,
)

__all__ = [
    "CERConfig",
    "CERMember",
    "CERPlant",
    "CERPOD",
    "CERSubject",
    "build_cer_package",
    "calculate_incentives",
    "calculate_shared_energy",
    "allocate_shared_energy",
    "check_eligibility",
    "check_primary_cabin",
    "regole_m6",
]
