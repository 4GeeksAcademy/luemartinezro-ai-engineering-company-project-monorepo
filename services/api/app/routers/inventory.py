"""
HealthCore — Medical supply inventory router.

All endpoints require a valid Bearer token.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.db.tinydb import get_table
from app.models.inventory import (
    OrderCreate,
    OrderResponse,
    OrderType,
    ProductResponse,
)

router = APIRouter(
    prefix="/inventory",
    tags=["inventory"],
    dependencies=[Depends(get_current_user)],
)

PRODUCTS_TABLE = "inventory_products"
ORDERS_TABLE = "inventory_orders"


def _get_product_or_404(product_id: int) -> dict:
    doc = get_table(PRODUCTS_TABLE).get(doc_id=product_id)
    if doc is None:
        raise HTTPException(status_code=404, detail=f"Product with ID '{product_id}' not found.")
    return doc


def _create_order(data: OrderCreate, order_type: OrderType, user: dict) -> OrderResponse:
    product = _get_product_or_404(data.product_id)
    stock = product.get("current_stock", 0)

    if order_type == OrderType.OUTBOUND:
        if data.quantity > stock:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Insufficient stock for '{product['name']}': "
                    f"available {stock}, requested {data.quantity}."
                ),
            )
        new_stock = stock - data.quantity
    else:
        new_stock = stock + data.quantity

    order = {
        "product_id": data.product_id,
        "product_name": product["name"],
        "quantity": data.quantity,
        "order_type": order_type.value,
        # Users are keyed by integer TinyDB id; exposed as a string identifier.
        "user_uuid": str(user["id"]),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    get_table(PRODUCTS_TABLE).update({"current_stock": new_stock}, doc_ids=[data.product_id])
    order_id = get_table(ORDERS_TABLE).insert(order)
    return OrderResponse(id=order_id, **order)


@router.get("/products", response_model=list[ProductResponse])
async def list_products():
    docs = get_table(PRODUCTS_TABLE).all()
    return [ProductResponse(id=d.doc_id, **d) for d in sorted(docs, key=lambda d: d["name"])]


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int):
    return ProductResponse(id=product_id, **_get_product_or_404(product_id))


@router.post("/orders/inbound", response_model=OrderResponse, status_code=201)
async def create_inbound_order(data: OrderCreate, user: dict = Depends(get_current_user)):
    return _create_order(data, OrderType.INBOUND, user)


@router.post("/orders/outbound", response_model=OrderResponse, status_code=201)
async def create_outbound_order(data: OrderCreate, user: dict = Depends(get_current_user)):
    return _create_order(data, OrderType.OUTBOUND, user)


@router.get("/orders", response_model=list[OrderResponse])
async def list_orders():
    docs = get_table(ORDERS_TABLE).all()
    orders = [OrderResponse(id=d.doc_id, **d) for d in docs]
    return sorted(orders, key=lambda o: o.created_at, reverse=True)
