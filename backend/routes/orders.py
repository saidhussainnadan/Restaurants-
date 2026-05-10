"""
Order Routes - Order Management
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from backend.schemas import (
    OrderCreate, OrderResponse, OrderStatusUpdate, 
    OrderStatus, PaymentMethod, DeliveryType, UserRole
)
from backend.services.auth_service import get_current_user, get_current_admin
from backend.services.payment_service import payment_service
from database.models import Order, OrderItem, MenuItem, Restaurant, Payment, User,db

router = APIRouter(prefix="/api/orders", tags=["Orders"])

@router.post("/", response_model=OrderResponse)
async def create_order(
    order_data: OrderCreate,
    db_session: Session = Depends(db.get_session)
):
    """Create a new order (called by AI agent after customer confirms)."""

    restaurant = db_session.query(Restaurant).filter(Restaurant.id == order_data.restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    subtotal = 0.0
    order_items = []

    for item_data in order_data.items:
        menu_item = db_session.query(MenuItem).filter(
            MenuItem.id == item_data.menu_item_id,
            MenuItem.restaurant_id == order_data.restaurant_id
        ).first()

        if not menu_item:
            raise HTTPException(status_code=404, detail=f"Menu item {item_data.menu_item_id} not found")

        if not menu_item.is_available:
            raise HTTPException(status_code=400, detail=f"{menu_item.name} is not available")

        item_total = menu_item.price * item_data.quantity
        subtotal += item_total

        order_items.append({
            "menu_item_id": menu_item.id,
            "quantity": item_data.quantity,
            "unit_price": menu_item.price,
            "total_price": item_total,
            "special_instructions": item_data.special_instructions
        })

    tax = subtotal * 0.16
    delivery_fee = 100.0 if order_data.delivery_type == DeliveryType.DELIVERY else 0.0
    total = subtotal + tax + delivery_fee

    order = Order(
        restaurant_id=order_data.restaurant_id,
        customer_phone=order_data.customer_phone,
        customer_name=order_data.customer_name,
        customer_address=order_data.customer_address,
        delivery_type=order_data.delivery_type,
        pickup_time=order_data.pickup_time,
        subtotal=subtotal,
        tax=tax,
        delivery_fee=delivery_fee,
        total_amount=total,
        status=OrderStatus.CONFIRMED,
        payment_method=order_data.payment_method,
        payment_status="pending",
        notes=order_data.notes
    )

    db_session.add(order)
    db_session.flush()

    for item in order_items:
        order_item = OrderItem(
            order_id=order.id,
            menu_item_id=item["menu_item_id"],
            quantity=item["quantity"],
            unit_price=item["unit_price"],
            total_price=item["total_price"],
            special_instructions=item["special_instructions"]
        )
        db_session.add(order_item)

    payment_result = payment_service.create_payment(
        method=order_data.payment_method.value,
        order_id=order.id,
        amount=total,
        customer_phone=order_data.customer_phone
    )

    payment = Payment(
        order_id=order.id,
        method=order_data.payment_method,
        amount=total,
        transaction_id=payment_result.get("transaction_id"),
        payment_url=payment_result.get("payment_url"),
        status="pending",
        response_data=payment_result
    )
    db_session.add(payment)

    db_session.commit()
    db_session.refresh(order)

    return _format_order_response(order)

@router.get("/", response_model=List[OrderResponse])
async def list_orders(
    restaurant_id: int = None,
    status: OrderStatus = None,
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_user)
):
    """List orders (filtered by restaurant for owners)."""

    query = db_session.query(Order)

    if current_user.role == UserRole.RESTAURANT:
        restaurant = db_session.query(Restaurant).filter(Restaurant.owner_id == current_user.id).first()
        if restaurant:
            query = query.filter(Order.restaurant_id == restaurant.id)
    elif restaurant_id:
        query = query.filter(Order.restaurant_id == restaurant_id)

    if status:
        query = query.filter(Order.status == status)

    orders = query.order_by(Order.created_at.desc()).all()
    return [_format_order_response(o) for o in orders]

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_user)
):
    """Get order details."""
    order = db_session.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if current_user.role == UserRole.RESTAURANT:
        restaurant = db_session.query(Restaurant).filter(Restaurant.owner_id == current_user.id).first()
        if not restaurant or order.restaurant_id != restaurant.id:
            raise HTTPException(status_code=403, detail="Access denied")

    return _format_order_response(order)

@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: int,
    status_update: OrderStatusUpdate,
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_user)
):
    """Update order status (Restaurant owner or Admin)."""

    order = db_session.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if current_user.role == UserRole.RESTAURANT:
        restaurant = db_session.query(Restaurant).filter(Restaurant.owner_id == current_user.id).first()
        if not restaurant or order.restaurant_id != restaurant.id:
            raise HTTPException(status_code=403, detail="Access denied")

    order.status = status_update.status
    db_session.commit()
    db_session.refresh(order)

    return _format_order_response(order)

@router.post("/{order_id}/payment/callback")
async def payment_callback(
    order_id: int,
    callback_data: dict,
    db_session: Session = Depends(db.get_session)
):
    """Handle payment callback from JazzCash/EasyPaisa."""

    order = db_session.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    payment = db_session.query(Payment).filter(Payment.order_id == order_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment record not found")

    result = payment_service.verify_payment(
        method=payment.method.value,
        transaction_id=payment.transaction_id,
        response_data=callback_data
    )

    if result["success"]:
        payment.status = result["status"]
        order.payment_status = result["status"]

        if result["status"] == "completed":
            order.status = OrderStatus.CONFIRMED

    payment.response_data = callback_data
    db_session.commit()

    return result

def _format_order_response(order: Order) -> dict:
    """Format order for API response."""
    return {
        "id": order.id,
        "restaurant_id": order.restaurant_id,
        "customer_phone": order.customer_phone,
        "customer_name": order.customer_name,
        "customer_address": order.customer_address,
        "delivery_type": order.delivery_type,
        "pickup_time": order.pickup_time,
        "subtotal": order.subtotal,
        "tax": order.tax,
        "delivery_fee": order.delivery_fee,
        "total_amount": order.total_amount,
        "status": order.status,
        "payment_method": order.payment_method,
        "payment_status": order.payment_status.value if order.payment_status else "pending",
        "notes": order.notes,
        "items": [
            {
                "id": item.id,
                "menu_item_id": item.menu_item_id,
                "menu_item_name": item.menu_item.name if item.menu_item else None,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "total_price": item.total_price,
                "special_instructions": item.special_instructions
            }
            for item in order.items
        ],
        "created_at": order.created_at,
        "updated_at": order.updated_at
    }
