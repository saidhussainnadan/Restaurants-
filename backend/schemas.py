"""
Pydantic Schemas for API Request/Response Validation
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

# ───────────────────────────────────────────────
# ENUMS
# ───────────────────────────────────────────────
class UserRole(str, Enum):
    ADMIN = "admin"
    RESTAURANT = "restaurant"

class OrderStatus(str, Enum):
    TAKING_ORDER = "taking_order"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    DISPATCHED = "dispatched"
    READY_FOR_PICKUP = "ready_for_pickup"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

class PaymentMethod(str, Enum):
    JAZZCASH = "jazzcash"
    EASYPAISA = "easypaisa"
    COD = "cod"

class DeliveryType(str, Enum):
    DELIVERY = "delivery"
    PICKUP = "pickup"

# ───────────────────────────────────────────────
# AUTH SCHEMAS
# ───────────────────────────────────────────────
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[UserRole] = None

class UserLogin(BaseModel):
    username: str
    password: str

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: Optional[str] = None
    password: str = Field(..., min_length=6)
    role: UserRole = UserRole.RESTAURANT

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: Optional[str]
    role: UserRole
    is_active: bool
    created_at: datetime

# ───────────────────────────────────────────────
# RESTAURANT SCHEMAS
# ───────────────────────────────────────────────
class RestaurantCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    whatsapp_number: str = Field(..., min_length=10, max_length=20)
    description: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    owner_username: Optional[str] = None  # For admin to assign owner
    owner_password: Optional[str] = None

class RestaurantUpdate(BaseModel):
    name: Optional[str] = None
    whatsapp_number: Optional[str] = None
    description: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None

class RestaurantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    whatsapp_number: str
    description: Optional[str]
    address: Optional[str]
    phone: Optional[str]
    is_active: bool
    created_at: datetime
    owner_id: Optional[int]
    menu_count: Optional[int] = 0
    order_count: Optional[int] = 0

# ───────────────────────────────────────────────
# MENU ITEM SCHEMAS
# ───────────────────────────────────────────────
class MenuItemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    price: float = Field(..., gt=0)
    category: str = Field(default="general", max_length=100)
    is_available: bool = True
    image_url: Optional[str] = None

class MenuItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None
    is_available: Optional[bool] = None
    image_url: Optional[str] = None

class MenuItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    restaurant_id: int
    name: str
    description: Optional[str]
    price: float
    category: str
    is_available: bool
    image_url: Optional[str]
    created_at: datetime

# ───────────────────────────────────────────────
# ORDER SCHEMAS
# ───────────────────────────────────────────────
class OrderItemCreate(BaseModel):
    menu_item_id: int
    quantity: int = Field(..., ge=1)
    special_instructions: Optional[str] = None

class OrderCreate(BaseModel):
    restaurant_id: int
    customer_phone: str
    customer_name: Optional[str] = None
    customer_address: Optional[str] = None
    delivery_type: DeliveryType
    pickup_time: Optional[datetime] = None
    items: List[OrderItemCreate]
    payment_method: PaymentMethod
    notes: Optional[str] = None

class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    menu_item_id: int
    menu_item_name: Optional[str] = None
    quantity: int
    unit_price: float
    total_price: float
    special_instructions: Optional[str]

class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    restaurant_id: int
    customer_phone: str
    customer_name: Optional[str]
    customer_address: Optional[str]
    delivery_type: DeliveryType
    pickup_time: Optional[datetime]
    subtotal: float
    tax: float
    delivery_fee: float
    total_amount: float
    status: OrderStatus
    payment_method: Optional[PaymentMethod]
    payment_status: str
    notes: Optional[str]
    items: List[OrderItemResponse]
    created_at: datetime
    updated_at: datetime

class OrderStatusUpdate(BaseModel):
    status: OrderStatus

# ───────────────────────────────────────────────
# PAYMENT SCHEMAS
# ───────────────────────────────────────────────
class PaymentCreate(BaseModel):
    order_id: int
    method: PaymentMethod
    amount: float

class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    method: PaymentMethod
    amount: float
    transaction_id: Optional[str]
    payment_url: Optional[str]
    status: str
    created_at: datetime

class PaymentCallback(BaseModel):
    transaction_id: str
    status: str
    response_data: Optional[Dict[str, Any]] = None

# ───────────────────────────────────────────────
# WHATSAPP WEBHOOK SCHEMAS
# ───────────────────────────────────────────────
class WhatsAppMessage(BaseModel):
    from_number: str
    to_number: str
    message_type: str  # "text", "voice", "image", "location"
    body: Optional[str] = None
    media_url: Optional[str] = None
    timestamp: Optional[datetime] = None

class WhatsAppResponse(BaseModel):
    to_number: str
    message: str
    message_type: str = "text"  # "text" or "voice"
    voice_url: Optional[str] = None

# ───────────────────────────────────────────────
# SESSION SCHEMAS
# ───────────────────────────────────────────────
class SessionData(BaseModel):
    restaurant_id: int
    order_items: List[Dict[str, Any]] = []
    subtotal: float = 0.0
    delivery_type: Optional[str] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_address: Optional[str] = None
    payment_method: Optional[str] = None
    payment_status: str = "pending"
    order_status: str = "takingorder"
    session_language: str = "english"
    last_intent: Optional[str] = None

class SessionUpdate(BaseModel):
    session_data: Dict[str, Any]
