"""
HealthCore — Medical supply inventory models.

Products are medical supplies stocked by HealthCore clinics.
Orders are stock movements: inbound (delivery received) or outbound (consumption/exit).
"""

from enum import Enum

from pydantic import BaseModel, Field


class ProductCategory(str, Enum):
    MEDICAL_SUPPLIES = "medical_supplies"
    PHARMACEUTICALS = "pharmaceuticals"
    MEDICAL_EQUIPMENT = "medical_equipment"
    ADMINISTRATIVE = "administrative"


class OrderType(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    sku: str = Field(..., min_length=1, max_length=40)
    unit: str = Field(..., min_length=1, max_length=40)
    category: ProductCategory
    supplier: str = Field(..., min_length=1, max_length=120)
    min_stock: int = Field(..., ge=0)
    current_stock: int = Field(0, ge=0)


class ProductResponse(ProductCreate):
    id: int


class OrderCreate(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0, le=100000)


class OrderResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    quantity: int
    order_type: OrderType
    user_uuid: str
    created_at: str
