"""
Inventory ORM models — SQLModel table classes for the HealthCore stock system.

Entities:
  - MedicalSupply: a product item stored at a clinic (warehouse/branch).
  - InboundOrder:  adds stock to a supply at a clinic (positive movement).
  - OutboundOrder: removes stock from a supply at a clinic (negative movement).

Stock is always computed as SUM(inbound) - SUM(outbound) — never stored directly.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlmodel import Field, Relationship, SQLModel


# ── Medical Supply ──────────────────────────────────────────────────────────


class MedicalSupplyBase(SQLModel):
    """Shared fields for MedicalSupply."""

    name: str = Field(index=True, max_length=255)
    sku: str = Field(unique=True, index=True, max_length=100)
    category: str = Field(index=True, max_length=100)  # e.g. clinical_equipment, it_system, etc.
    description: Optional[str] = Field(default=None, max_length=1000)
    warehouse: str = Field(index=True, max_length=100)  # clinic branch e.g. austin_north
    unit: str = Field(default="unit", max_length=50)  # e.g. unit, box, pack
    is_active: bool = Field(default=True)


class MedicalSupply(MedicalSupplyBase, table=True):
    """ORM model — stored in Supabase as the 'medicalsupport' table."""

    __tablename__: str = "medical_supply"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Relationships
    inbound_orders: list["InboundOrder"] = Relationship(back_populates="medical_supply")
    outbound_orders: list["OutboundOrder"] = Relationship(back_populates="medical_supply")


# ── Inbound Order ───────────────────────────────────────────────────────────


class InboundOrderBase(SQLModel):
    """Shared fields for inbound orders."""

    quantity: Decimal = Field(max_digits=12, decimal_places=2, ge=0)
    user_uuid: str = Field(max_length=255, description="ID of the user who created the order")
    warehouse: str = Field(index=True, max_length=100)  # clinic branch
    notes: Optional[str] = Field(default=None, max_length=2000)


class InboundOrder(InboundOrderBase, table=True):
    """ORM model — inbound movement (adds stock)."""

    __tablename__: str = "inbound_order"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    medical_supply_id: int = Field(foreign_key="medical_supply.id")
    medical_supply: MedicalSupply = Relationship(back_populates="inbound_orders")


# ── Outbound Order ──────────────────────────────────────────────────────────


class OutboundOrderBase(SQLModel):
    """Shared fields for outbound orders."""

    quantity: Decimal = Field(max_digits=12, decimal_places=2, ge=0)
    user_uuid: str = Field(max_length=255, description="ID of the user who created the order")
    warehouse: str = Field(index=True, max_length=100)  # clinic branch
    notes: Optional[str] = Field(default=None, max_length=2000)


class OutboundOrder(OutboundOrderBase, table=True):
    """ORM model — outbound movement (removes stock)."""

    __tablename__: str = "outbound_order"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    medical_supply_id: int = Field(foreign_key="medical_supply.id")
    medical_supply: MedicalSupply = Relationship(back_populates="outbound_orders")