"""
Session Manager - Handles customer conversation state using Redis
"""
import json
import redis
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

class SessionManager:
    """Manages conversation sessions for WhatsApp customers."""

    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        try:
            self.redis_client = redis.from_url(redis_url, decode_responses=True)
            self.redis_client.ping()
            self.use_redis = True
        except (redis.ConnectionError, redis.ResponseError):
            # Fallback to in-memory storage if Redis is unavailable
            self.sessions: Dict[str, Dict[str, Any]] = {}
            self.use_redis = False
            print("⚠️ Redis not available. Using in-memory session storage.")

    def _get_key(self, restaurant_id: int, customer_phone: str) -> str:
        """Generate a unique session key."""
        return f"session:{restaurant_id}:{customer_phone}"

    def get_session(self, restaurant_id: int, customer_phone: str) -> Dict[str, Any]:
        """Get session data for a customer."""
        key = self._get_key(restaurant_id, customer_phone)

        if self.use_redis:
            data = self.redis_client.get(key)
            if data:
                return json.loads(data)
        else:
            if key in self.sessions:
                return self.sessions[key].copy()

        # Return default session
        return {
            "restaurant_id": restaurant_id,
            "order_items": [],
            "subtotal": 0.0,
            "delivery_type": None,
            "customer_name": None,
            "customer_phone": customer_phone,
            "customer_address": None,
            "payment_method": None,
            "payment_status": "pending",
            "order_status": "takingorder",
            "session_language": "english",
            "last_intent": None,
            "created_at": datetime.utcnow().isoformat()
        }

    def update_session(self, restaurant_id: int, customer_phone: str, data: Dict[str, Any]) -> None:
        """Update session data for a customer."""
        key = self._get_key(restaurant_id, customer_phone)
        data["last_updated"] = datetime.utcnow().isoformat()

        if self.use_redis:
            # Expire after 2 hours of inactivity
            self.redis_client.setex(key, 7200, json.dumps(data))
        else:
            self.sessions[key] = data

    def clear_session(self, restaurant_id: int, customer_phone: str) -> None:
        """Clear a customer's session."""
        key = self._get_key(restaurant_id, customer_phone)

        if self.use_redis:
            self.redis_client.delete(key)
        else:
            self.sessions.pop(key, None)

    def add_order_item(self, restaurant_id: int, customer_phone: str, 
                       item_id: int, item_name: str, price: float, quantity: int = 1) -> Dict[str, Any]:
        """Add an item to the customer's order."""
        session = self.get_session(restaurant_id, customer_phone)

        # Check if item already exists
        for item in session["order_items"]:
            if item["item_id"] == item_id:
                item["quantity"] += quantity
                item["total"] = item["quantity"] * item["unit_price"]
                break
        else:
            session["order_items"].append({
                "item_id": item_id,
                "name": item_name,
                "unit_price": price,
                "quantity": quantity,
                "total": price * quantity
            })

        # Recalculate subtotal
        session["subtotal"] = sum(item["total"] for item in session["order_items"])

        self.update_session(restaurant_id, customer_phone, session)
        return session

    def remove_order_item(self, restaurant_id: int, customer_phone: str, item_id: int) -> Dict[str, Any]:
        """Remove an item from the customer's order."""
        session = self.get_session(restaurant_id, customer_phone)
        session["order_items"] = [item for item in session["order_items"] if item["item_id"] != item_id]
        session["subtotal"] = sum(item["total"] for item in session["order_items"])
        self.update_session(restaurant_id, customer_phone, session)
        return session

# Singleton instance
session_manager = SessionManager()
