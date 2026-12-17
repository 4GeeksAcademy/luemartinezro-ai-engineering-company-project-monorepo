"""
Inventory Management Router — FastAPI endpoints for the HealthCore stock system.

All endpoints require authentication.
Prefix: /inventory
"""

from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.security import get_current_user
from app.db.inventory import get_db
from app.models.inventory import (
    InboundOrder,
    MedicalSupply,
    OutboundOrder,
)
from app.schemas.inventory import (
    InboundOrderCreate,
    InboundOrderResponse,
    MedicalSupplyCreate,
    MedicalSupplyListResponse,
    MedicalSupplyResponse,
    MedicalSupplyUpdate,
    OrderListResponse,
    OutboundOrderCreate,
    OutboundOrderResponse,
)

router = APIRouter(prefix="/inventory", tags=["inventory"])


# ── Helper: compute current stock for a supply at a warehouse ───────────────


def _compute_stock(
    supply_id: int,
    warehouse: str,
    db: Session,
) -> Decimal:
    """Compute current stock as SUM(inbound) - SUM(outbound)."""
    inbound_sum = db.execute(
        select(func.coalesce(func.sum(InboundOrder.quantity), 0)).where(
            InboundOrder.medical_supply_id == supply_id,
            InboundOrder.warehouse == warehouse,
        )
    ).scalar()

    outbound_sum = db.execute(
        select(func.coalesce(func.sum(OutboundOrder.quantity), 0)).where(
            OutboundOrder.medical_supply_id == supply_id,
            OutboundOrder.warehouse == warehouse,
        )
    ).scalar()

    return Decimal(str(inbound_sum or 0)) - Decimal(str(outbound_sum or 0))


# ── Medical Supply Endpoints ────────────────────────────────────────────────


@router.get("/products", response_model=MedicalSupplyListResponse)
async def list_products(
    search: Optional[str] = Query(None, max_length=100),
    category: Optional[str] = Query(None, max_length=100),
    warehouse: Optional[str] = Query(None, max_length=100),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all medical supplies with computed stock per warehouse."""
    query = select(MedicalSupply)

    if search:
        query = query.where(MedicalSupply.name.ilike(f"%{search}%"))
    if category:
        query = query.where(MedicalSupply.category == category)
    if warehouse:
        query = query.where(MedicalSupply.warehouse == warehouse)

    query = query.offset(skip).limit(limit)
    items = db.exec(query).all()

    total_query = select(func.count(MedicalSupply.id))
    if search:
        total_query = total_query.where(MedicalSupply.name.ilike(f"%{search}%"))
    if category:
        total_query = total_query.where(MedicalSupply.category == category)
    if warehouse:
        total_query = total_query.where(MedicalSupply.warehouse == warehouse)

    total = db.exec(total_query).one()

    # Compute stock per item per warehouse
    result_items = []
    for item in items:
        stock = _compute_stock(item.id, item.warehouse, db)
        result_items.append(
            MedicalSupplyResponse(
                id=item.id,
                name=item.name,
                sku=item.sku,
                category=item.category,
                description=item.description,
                warehouse=item.warehouse,
                unit=item.unit,
                is_active=item.is_active,
                current_stock=stock,
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
        )

    return MedicalSupplyListResponse(items=result_items, total=total)


@router.post("/products", response_model=MedicalSupplyResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    payload: MedicalSupplyCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new medical supply."""
    supply = MedicalSupply(**payload.model_dump())
    db.add(supply)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A product with this SKU already exists.",
        )
    db.refresh(supply)

    return MedicalSupplyResponse(
        id=supply.id,
        name=supply.name,
        sku=supply.sku,
        category=supply.category,
        description=supply.description,
        warehouse=supply.warehouse,
        unit=supply.unit,
        is_active=supply.is_active,
        current_stock=Decimal("0.00"),
        created_at=supply.created_at,
        updated_at=supply.updated_at,
    )


@router.get("/products/{product_id}", response_model=MedicalSupplyResponse)
async def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get a single medical supply with computed stock.
    
    When a supply exists at multiple warehouses, stock is computed
    specifically for the warehouse where it is registered.
    """
    supply = db.get(MedicalSupply, product_id)
    if not supply:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medical supply not found",
        )

    stock = _compute_stock(supply.id, supply.warehouse, db)

    return MedicalSupplyResponse(
        id=supply.id,
        name=supply.name,
        sku=supply.sku,
        category=supply.category,
        description=supply.description,
        warehouse=supply.warehouse,
        unit=supply.unit,
        is_active=supply.is_active,
        current_stock=stock,
        created_at=supply.created_at,
        updated_at=supply.updated_at,
    )


@router.patch("/products/{product_id}", response_model=MedicalSupplyResponse)
async def update_product(
    product_id: int,
    payload: MedicalSupplyUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Update a medical supply."""
    supply = db.get(MedicalSupply, product_id)
    if not supply:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medical supply not found",
        )

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(supply, field, value)

    db.add(supply)
    db.commit()
    db.refresh(supply)

    stock = _compute_stock(supply.id, supply.warehouse, db)

    return MedicalSupplyResponse(
        id=supply.id,
        name=supply.name,
        sku=supply.sku,
        category=supply.category,
        description=supply.description,
        warehouse=supply.warehouse,
        unit=supply.unit,
        is_active=supply.is_active,
        current_stock=stock,
        created_at=supply.created_at,
        updated_at=supply.updated_at,
    )


# ── Inbound Orders ──────────────────────────────────────────────────────────


@router.post("/orders/inbound", response_model=InboundOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_inbound_order(
    payload: InboundOrderCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create an inbound order — adds stock to the specified supply."""
    supply = db.get(MedicalSupply, payload.medical_supply_id)
    if not supply:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medical supply not found",
        )

    order = InboundOrder(
        medical_supply_id=payload.medical_supply_id,
        quantity=payload.quantity,
        user_uuid=str(current_user["id"]),
        warehouse=payload.warehouse,
        notes=payload.notes,
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    return InboundOrderResponse(
        id=order.id,
        medical_supply_id=order.medical_supply_id,
        quantity=order.quantity,
        user_uuid=order.user_uuid,
        warehouse=order.warehouse,
        notes=order.notes,
        created_at=order.created_at,
    )


# ── Outbound Orders ─────────────────────────────────────────────────────────


@router.post("/orders/outbound", response_model=OutboundOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_outbound_order(
    payload: OutboundOrderCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create an outbound order — removes stock from the specified supply.
    
    Validates that sufficient stock exists before creating the order.
    """
    supply = db.get(MedicalSupply, payload.medical_supply_id)
    if not supply:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medical supply not found",
        )

    current_stock = _compute_stock(payload.medical_supply_id, payload.warehouse, db)

    if current_stock < payload.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Insufficient stock. Requested: {payload.quantity}, "
                f"available: {current_stock}"
            ),
        )

    order = OutboundOrder(
        medical_supply_id=payload.medical_supply_id,
        quantity=payload.quantity,
        user_uuid=str(current_user["id"]),
        warehouse=payload.warehouse,
        notes=payload.notes,
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    return OutboundOrderResponse(
        id=order.id,
        medical_supply_id=order.medical_supply_id,
        quantity=order.quantity,
        user_uuid=order.user_uuid,
        warehouse=order.warehouse,
        notes=order.notes,
        created_at=order.created_at,
    )


# ── List Orders ─────────────────────────────────────────────────────────────


@router.get("/orders", response_model=OrderListResponse)
async def list_orders(
    medical_supply_id: Optional[int] = Query(None),
    warehouse: Optional[str] = Query(None, max_length=100),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List inbound and outbound orders for a supply/warehouse."""
    inbound_query = select(InboundOrder)
    outbound_query = select(OutboundOrder)

    if medical_supply_id:
        inbound_query = inbound_query.where(InboundOrder.medical_supply_id == medical_supply_id)
        outbound_query = outbound_query.where(OutboundOrder.medical_supply_id == medical_supply_id)
    if warehouse:
        inbound_query = inbound_query.where(InboundOrder.warehouse == warehouse)
        outbound_query = outbound_query.where(OutboundOrder.warehouse == warehouse)

    inbound_items = db.exec(inbound_query.offset(skip).limit(limit)).all()
    outbound_items = db.exec(outbound_query.offset(skip).limit(limit)).all()

    inbound_responses = [
        InboundOrderResponse(
            id=o.id,
            medical_supply_id=o.medical_supply_id,
            quantity=o.quantity,
            user_uuid=o.user_uuid,
            warehouse=o.warehouse,
            notes=o.notes,
            created_at=o.created_at,
        )
        for o in inbound_items
    ]

    outbound_responses = [
        OutboundOrderResponse(
            id=o.id,
            medical_supply_id=o.medical_supply_id,
            quantity=o.quantity,
            user_uuid=o.user_uuid,
            warehouse=o.warehouse,
            notes=o.notes,
            created_at=o.created_at,
        )
        for o in outbound_items
    ]

    return OrderListResponse(
        inbound=inbound_responses,
        outbound=outbound_responses,
        total_inbound=len(inbound_responses),
        total_outbound=len(outbound_responses),
    )