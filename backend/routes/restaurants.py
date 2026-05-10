"""
Restaurant Routes - CRUD for Restaurants (Admin only)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from backend.schemas import RestaurantCreate, RestaurantUpdate, RestaurantResponse, UserRole
from backend.services.auth_service import get_current_admin, get_current_user, get_password_hash
from backend.services.session_manager import session_manager
from database.models import Restaurant, User, db

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])

@router.post("/", response_model=RestaurantResponse)
async def create_restaurant(
    restaurant_data: RestaurantCreate,
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_admin)
):
    """Register a new restaurant (Admin only)."""

    # Check if WhatsApp number already registered
    if db_session.query(Restaurant).filter(Restaurant.whatsapp_number == restaurant_data.whatsapp_number).first():
        raise HTTPException(status_code=400, detail="WhatsApp number already registered")

    # Create owner user if credentials provided
    owner_id = None
    if restaurant_data.owner_username and restaurant_data.owner_password:
        if db_session.query(User).filter(User.username == restaurant_data.owner_username).first():
            raise HTTPException(status_code=400, detail="Owner username already exists")

        owner = User(
            username=restaurant_data.owner_username,
            hashed_password=get_password_hash(restaurant_data.owner_password),
            role=UserRole.RESTAURANT,
            is_active=True
        )
        db_session.add(owner)
        db_session.flush()
        owner_id = owner.id

    # Create restaurant
    restaurant = Restaurant(
        name=restaurant_data.name,
        whatsapp_number=restaurant_data.whatsapp_number,
        description=restaurant_data.description,
        address=restaurant_data.address,
        phone=restaurant_data.phone,
        owner_id=owner_id,
        is_active=True
    )

    db_session.add(restaurant)
    db_session.commit()
    db_session.refresh(restaurant)

    return restaurant

@router.get("/", response_model=List[RestaurantResponse])
async def list_restaurants(
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_user)
):
    """List all restaurants (Admin sees all, Restaurant sees own)."""

    if current_user.role == UserRole.ADMIN:
        restaurants = db_session.query(Restaurant).all()
    else:
        restaurants = db_session.query(Restaurant).filter(Restaurant.owner_id == current_user.id).all()

    # Add counts
    result = []
    for r in restaurants:
        data = {
            "id": r.id,
            "name": r.name,
            "whatsapp_number": r.whatsapp_number,
            "description": r.description,
            "address": r.address,
            "phone": r.phone,
            "is_active": r.is_active,
            "created_at": r.created_at,
            "owner_id": r.owner_id,
            "menu_count": len(r.menu_items),
            "order_count": len(r.orders)
        }
        result.append(data)

    return result

@router.get("/{restaurant_id}", response_model=RestaurantResponse)
async def get_restaurant(
    restaurant_id: int,
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_user)
):
    """Get restaurant details."""
    restaurant = db_session.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    # Check permissions
    if current_user.role != UserRole.ADMIN and restaurant.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "whatsapp_number": restaurant.whatsapp_number,
        "description": restaurant.description,
        "address": restaurant.address,
        "phone": restaurant.phone,
        "is_active": restaurant.is_active,
        "created_at": restaurant.created_at,
        "owner_id": restaurant.owner_id,
        "menu_count": len(restaurant.menu_items),
        "order_count": len(restaurant.orders)
    }

@router.patch("/{restaurant_id}", response_model=RestaurantResponse)
async def update_restaurant(
    restaurant_id: int,
    restaurant_data: RestaurantUpdate,
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_user)
):
    """Update restaurant details."""
    restaurant = db_session.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    if current_user.role != UserRole.ADMIN and restaurant.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    update_data = restaurant_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(restaurant, field, value)

    db_session.commit()
    db_session.refresh(restaurant)

    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "whatsapp_number": restaurant.whatsapp_number,
        "description": restaurant.description,
        "address": restaurant.address,
        "phone": restaurant.phone,
        "is_active": restaurant.is_active,
        "created_at": restaurant.created_at,
        "owner_id": restaurant.owner_id,
        "menu_count": len(restaurant.menu_items),
        "order_count": len(restaurant.orders)
    }

@router.delete("/{restaurant_id}")
async def delete_restaurant(
    restaurant_id: int,
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_admin)
):
    """Delete a restaurant (Admin only)."""
    restaurant = db_session.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    db_session.delete(restaurant)
    db_session.commit()

    return {"message": "Restaurant deleted successfully"}
