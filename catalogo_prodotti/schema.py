from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    brand: Mapped[str] = mapped_column(String(120))
    model: Mapped[str] = mapped_column(String(180), unique=True)
    kind: Mapped[str] = mapped_column(String(30))
    source: Mapped[str | None] = mapped_column(String(500), nullable=True)
    parse_status: Mapped[str] = mapped_column(String(40), default="PARSED")
    raw_fields: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ModuleSpec(Base):
    __tablename__ = "module_specs"
    product_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pmax_w: Mapped[float | None] = mapped_column(Float)
    vmpp_v: Mapped[float | None] = mapped_column(Float)
    impp_a: Mapped[float | None] = mapped_column(Float)
    voc_v: Mapped[float | None] = mapped_column(Float)
    isc_a: Mapped[float | None] = mapped_column(Float)
    efficiency_pct: Mapped[float | None] = mapped_column(Float)
    temp_coefficients: Mapped[dict[str, float | None]] = mapped_column(JSON, default=dict)
    length_mm: Mapped[float | None] = mapped_column(Float)
    width_mm: Mapped[float | None] = mapped_column(Float)
    thickness_mm: Mapped[float | None] = mapped_column(Float)
    weight_kg: Mapped[float | None] = mapped_column(Float)


class InverterSpec(Base):
    __tablename__ = "inverter_specs"
    product_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pac_w: Mapped[float | None] = mapped_column(Float)
    pdc_w: Mapped[float | None] = mapped_column(Float)
    smax_va: Mapped[float | None] = mapped_column(Float)
    n_mppt: Mapped[int | None] = mapped_column(Integer)
    n_dc_inputs: Mapped[int | None] = mapped_column(Integer)
    mppt_vmin: Mapped[float | None] = mapped_column(Float)
    mppt_vmax: Mapped[float | None] = mapped_column(Float)
    vmax_dc_v: Mapped[float | None] = mapped_column(Float)
    imax_mppt_a: Mapped[float | None] = mapped_column(Float)
    iscmax_mppt_a: Mapped[float | None] = mapped_column(Float)
    efficiency_pct: Mapped[float | None] = mapped_column(Float)


class BatterySpec(Base):
    __tablename__ = "battery_specs"
    product_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    capacities_kwh: Mapped[list[float]] = mapped_column(JSON, default=list)
    module_kwh: Mapped[float | None] = mapped_column(Float)
    chemistry: Mapped[str | None] = mapped_column(String(80), nullable=True)
    voltage_min_v: Mapped[float | None] = mapped_column(Float)
    voltage_max_v: Mapped[float | None] = mapped_column(Float)
    nominal_voltage_v: Mapped[float | None] = mapped_column(Float)
    continuous_a: Mapped[float | None] = mapped_column(Float)
    peak_a: Mapped[float | None] = mapped_column(Float)
    dod_pct: Mapped[float | None] = mapped_column(Float)


def create_catalog(url: str = "sqlite:///storage/catalogo_prodotti.sqlite"):
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    return engine


def upsert_product(engine, parsed) -> int:
    Session = sessionmaker(engine)
    with Session.begin() as session:
        product = session.query(Product).filter_by(model=parsed.model).one_or_none()
        if product is None:
            product = Product(brand=parsed.brand, model=parsed.model, kind=parsed.kind,
                              source=parsed.source, parse_status=parsed.status, raw_fields=parsed.raw)
            session.add(product)
            session.flush()
        else:
            product.parse_status, product.raw_fields = parsed.status, parsed.raw
        if parsed.kind == "module":
            session.merge(ModuleSpec(product_id=product.id, **parsed.fields))
        elif parsed.kind == "inverter":
            session.merge(InverterSpec(product_id=product.id, **parsed.fields))
        elif parsed.kind == "battery":
            session.merge(BatterySpec(product_id=product.id, **parsed.fields))
        return product.id
