"""
Seed Data Script - Initialize database with sample data
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.models import db, User, Restaurant, MenuItem, UserRole
from backend.services.auth_service import get_password_hash
from sqlalchemy.orm import Session

def seed_database():
    """Populate database with initial sample data."""

    session = db.SessionLocal()

    try:
        # Create admin user
        admin = session.query(User).filter(User.username == "admin").first()
        if not admin:
            admin = User(
                username="admin",
                email="admin@restaurantai.com",
                hashed_password=get_password_hash("admin123"),
                role=UserRole.ADMIN,
                is_active=True
            )
            session.add(admin)
            session.flush()
            print("✅ Admin user created (admin / admin123)")

        # Create sample restaurant owner
        owner = session.query(User).filter(User.username == "karachifoods").first()
        if not owner:
            owner = User(
                username="karachifoods",
                email="owner@karachifoods.com",
                hashed_password=get_password_hash("password123"),
                role=UserRole.RESTAURANT,
                is_active=True
            )
            session.add(owner)
            session.flush()
            print("✅ Restaurant owner created (karachifoods / password123)")

        # Create sample restaurant
        restaurant = session.query(Restaurant).filter(Restaurant.whatsapp_number == "+923001234567").first()
        if not restaurant:
            restaurant = Restaurant(
                name="Karachi Foods",
                whatsapp_number="+923001234567",
                description="Authentic Pakistani cuisine delivered to your door",
                address="123 Main Street, Karachi",
                phone="+923001234567",
                owner_id=owner.id,
                is_active=True
            )
            session.add(restaurant)
            session.flush()
            print("✅ Sample restaurant created: Karachi Foods")

        # Create menu items
        menu_items = [
            {"name": "Chicken Biryani", "description": "Aromatic basmati rice with tender chicken", "price": 450, "category": "Rice"},
            {"name": "Beef Biryani", "description": "Spiced basmati rice with beef chunks", "price": 550, "category": "Rice"},
            {"name": "Chicken Karahi", "description": "Traditional karahi with fresh spices", "price": 800, "category": "Main Course"},
            {"name": "Mutton Karahi", "description": "Slow-cooked mutton in rich gravy", "price": 1200, "category": "Main Course"},
            {"name": "Chicken Tikka", "description": "Grilled chicken with tandoori masala", "price": 350, "category": "BBQ"},
            {"name": "Seekh Kebab", "description": "Minced beef kebabs with herbs", "price": 300, "category": "BBQ"},
            {"name": "Naan", "description": "Fresh tandoor-baked naan", "price": 50, "category": "Bread"},
            {"name": "Garlic Naan", "description": "Naan topped with garlic butter", "price": 80, "category": "Bread"},
            {"name": "Gulab Jamun", "description": "Sweet milk dumplings in syrup", "price": 150, "category": "Dessert"},
            {"name": "Kheer", "description": "Creamy rice pudding", "price": 120, "category": "Dessert"},
            {"name": "Mint Margarita", "description": "Refreshing mint lemonade", "price": 180, "category": "Drinks"},
            {"name": "Lassi", "description": "Traditional yogurt drink", "price": 100, "category": "Drinks"},
        ]

        for item_data in menu_items:
            existing = session.query(MenuItem).filter(
                MenuItem.name == item_data["name"],
                MenuItem.restaurant_id == restaurant.id
            ).first()

            if not existing:
                item = MenuItem(
                    restaurant_id=restaurant.id,
                    name=item_data["name"],
                    description=item_data["description"],
                    price=item_data["price"],
                    category=item_data["category"],
                    is_available=True
                )
                session.add(item)

        session.commit()
        print(f"✅ {len(menu_items)} menu items added to Karachi Foods")
        print("\n🎉 Database seeded successfully!")
        print("\nLogin credentials:")
        print("  Admin:    admin / admin123")
        print("  Owner:    karachifoods / password123")

    except Exception as e:
        session.rollback()
        print(f"❌ Error seeding database: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    db.create_tables()
    seed_database()
