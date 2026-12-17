"""
Inventory Pydantic schemas — request/response models separate from ORM.

Stock is always computed as SUM(inbound) - SUM(outbound) per warehouse.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


# ── Medical Supply ──────────────────────────────────────────────────────────


class MedicalSupplyCreate(BaseModel):
    """Payload to create a new medical supply."""

    name: str = Field(..., max_length=255)
    sku: str = Field(..., max_length=100)
    category: str = Field(..., max_length=100)
    description: Optional[str] = Field(default=None, max_length=1000)
    warehouse: str = Field(..., max_length=100)
    unit: str = Field(default="unit", max_length=50)


class MedicalSupplyUpdate(BaseModel):
    """Partial payload to update a medical supply."""

    name: Optional[str] = Field(default=None, max_length=255)
    sku: Optional[str] = Field(default=None, max_length=100)
    category: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = Field(default=None, max_length=1000)
    warehouse: Optional[str] = Field(default=None, max_length=100)
    unit: Optional[str] = Field(default=None, max_length=50)
    is_active: Optional[bool] = None


class MedicalSupplyResponse(BaseModel):
    """Response with computed stock."""

    id: int
    name: str
    sku: str
    category: str
    description: Optional[str] = None
    warehouse: str
    unit: str
    is_active: bool
    current_stock: Decimal = Field(default=Decimal("0.00"), description="Computed as SUM(inbound) - SUM(outbound)")
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MedicalSupplyListResponse(BaseModel):
    """Paginated list response."""

    items: list[MedicalSupplyResponse]
    total: int


# ── Inbound Order ───────────────────────────────────────────────────────────


class InboundOrderCreate(BaseModel):
    """Payload to create an inbound order (adds stock)."""

    medical_supply_id: int
    quantity: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    warehouse: str = Field(..., max_length=100)
    notes: Optional[str] = Field(default=None, max_length=2000)


class InboundOrderResponse(BaseModel):
    """Response for a single inbound order."""

    id: int
    medical_supply_id: int
    quantity: Decimal
    user_uuid: str
    warehouse: str
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Outbound Order ──────────────────────────────────────────────────────────


class OutboundOrderCreate(BaseModel):
    """Payload to create an outbound order (removes stock)."""

    medical_supply_id: int
    quantity: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    warehouse: str = Field(..., max_length=100)
    notes: Optional[str] = Field(default=None, max_length=2000)


class OutboundOrderResponse(BaseModel):
    """Response for a single outbound order."""

    id: int
    medical_supply_id: int
    quantity: Decimal
    user_uuid: str
    warehouse: str
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Order List ──────────────────────────────────────────────────────────────


class OrderListResponse(BaseModel):
    """Combined list of inbound and outbound orders."""

    inbound: list[InboundOrderResponse]
    outbound: list[OutboundOrderResponse]
    total_inbound: int
    total_outbound: int