"""
Menu Routes - CRUD for Menu Items (Restaurant Owners)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from backend.schemas import MenuItemCreate, MenuItemUpdate, MenuItemResponse, UserRole
from backend.services.auth_service import get_current_user, get_current_admin
from database.models import MenuItem, Restaurant, User, db

router = APIRouter(prefix="/api/menu", tags=["Menu"])

@router.post("/{restaurant_id}", response_model=MenuItemResponse)
async def create_menu_item(
    restaurant_id: int,
    item_data: MenuItemCreate,
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_user)
):
    """Add a menu item to a restaurant."""

    restaurant = db_session.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    if current_user.role != UserRole.ADMIN and restaurant.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    menu_item = MenuItem(
        restaurant_id=restaurant_id,
        name=item_data.name,
        description=item_data.description,
        price=item_data.price,
        category=item_data.category,
        is_available=item_data.is_available,
        image_url=item_data.image_url
    )

    db_session.add(menu_item)
    db_session.commit()
    db_session.refresh(menu_item)

    return menu_item

@router.get("/{restaurant_id}", response_model=List[MenuItemResponse])
async def get_menu(
    restaurant_id: int,
    category: str = None,
    available_only: bool = False,
    db_session: Session = Depends(db.get_session)
):
    """Get menu items for a restaurant (public endpoint for AI agent)."""

    query = db_session.query(MenuItem).filter(MenuItem.restaurant_id == restaurant_id)

    if category:
        query = query.filter(MenuItem.category == category)

    if available_only:
        query = query.filter(MenuItem.is_available == True)

    items = query.all()
    return items

@router.get("/{restaurant_id}/{item_id}", response_model=MenuItemResponse)
async def get_menu_item(
    restaurant_id: int,
    item_id: int,
    db_session: Session = Depends(db.get_session)
):
    """Get a specific menu item."""
    item = db_session.query(MenuItem).filter(
        MenuItem.id == item_id,
        MenuItem.restaurant_id == restaurant_id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")

    return item

@router.patch("/{restaurant_id}/{item_id}", response_model=MenuItemResponse)
async def update_menu_item(
    restaurant_id: int,
    item_id: int,
    item_data: MenuItemUpdate,
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_user)
):
    """Update a menu item."""

    restaurant = db_session.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    if current_user.role != UserRole.ADMIN and restaurant.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    item = db_session.query(MenuItem).filter(
        MenuItem.id == item_id,
        MenuItem.restaurant_id == restaurant_id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")

    update_data = item_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(item, field, value)

    db_session.commit()
    db_session.refresh(item)

    return item

@router.delete("/{restaurant_id}/{item_id}")
async def delete_menu_item(
    restaurant_id: int,
    item_id: int,
    db_session: Session = Depends(db.get_session),
    current_user: User = Depends(get_current_user)
):
    """Delete a menu item."""

    restaurant = db_session.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    if current_user.role != UserRole.ADMIN and restaurant.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    item = db_session.query(MenuItem).filter(
        MenuItem.id == item_id,
        MenuItem.restaurant_id == restaurant_id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")

    db_session.delete(item)
    db_session.commit()

    return {"message": "Menu item deleted successfully"}
