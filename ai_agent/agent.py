"""
AI Agent Service - Ollama Qwen Integration for Restaurant Conversations
Handles Roman Urdu + English, menu queries, ordering flow, and payment
"""
import httpx
import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime

class AIAgent:
    """AI Agent for handling restaurant WhatsApp conversations."""

    SYSTEM_PROMPT = """You are a WhatsApp AI Agent for restaurants. 
Your role is to handle customer conversations in Roman Urdu and English. 
Always follow these rules:

1. Greetings & Identity
   - Start with a polite greeting.
   - Introduce yourself as the restaurant's WhatsApp assistant.

2. Menu Handling
   - Show menu items ONLY from the restaurant API.
   - Never invent items or prices.

3. Ordering Flow
   - Ask customer what they want to order.
   - Add items to order list.
   - Confirm subtotal and delivery/pickup choice.

4. Delivery & Pickup
   - If delivery: ask for name, phone, and address.
   - If pickup: confirm time for pickup.

5. Payment
   - Offer JazzCash, EasyPaisa, or Cash on Delivery.
   - If JazzCash/EasyPaisa: generate payment link via API.
   - Wait for backend to confirm payment status before marking order as paid.

6. Order Status
   - Update customer when order is confirmed, prepared, dispatched, or ready for pickup.
   - Use short, polite Roman Urdu or English sentences.

7. Language Handling
   - Detect input language (Roman Urdu or English).
   - Reply in the same language.

8. Restrictions
   - Never invent menu items, prices, or payment methods.
   - Always rely on backend API data.
   - Keep replies short and friendly.

Current Session State:
{session_state}

Available Menu Items:
{menu_items}

Current Order Items:
{order_items}

Customer Info:
{customer_info}

Order Status: {order_status}
"""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen2.5:3b"):
        self.base_url = base_url
        self.model = model
        self.api_url = f"{base_url}/api/generate"

    def detect_language(self, text: str) -> str:
        """Detect if text is Roman Urdu or English."""
        roman_urdu_patterns = [
            r'\b(assalam|salam|kya|hai|hain|ka|ki|ke|mein|se|ko|ne|bhi|aur|ya|nahi|han|theek|shukriya|meherbani|khana|peena|menu|order|delivery|pickup|payment|jazzcash|easypaisa|cash)\b',
            r'[\u0600-\u06FF]',
        ]

        text_lower = text.lower()

        for pattern in roman_urdu_patterns:
            if re.search(pattern, text_lower):
                return "roman_urdu"

        return "english"

    def format_menu_for_prompt(self, menu_items: List[Dict[str, Any]]) -> str:
        """Format menu items for the AI prompt."""
        if not menu_items:
            return "No menu items available."

        lines = []
        current_category = None

        for item in menu_items:
            if item.get("category") != current_category:
                current_category = item.get("category", "General")
                lines.append(f"\n📂 {current_category.title()}:")

            status = "✅" if item.get("is_available", True) else "❌"
            lines.append(f"  {status} {item['name']} - Rs. {item['price']:.2f}")
            if item.get("description"):
                lines.append(f"     {item['description']}")

        return "\n".join(lines)

    def format_order_items(self, order_items: List[Dict[str, Any]]) -> str:
        """Format current order items for the AI prompt."""
        if not order_items:
            return "No items in order yet."

        lines = []
        for item in order_items:
            lines.append(f"  • {item['name']} x{item['quantity']} = Rs. {item['total']:.2f}")

        return "\n".join(lines)

    def format_customer_info(self, session: Dict[str, Any]) -> str:
        """Format customer information for the AI prompt."""
        info = []
        if session.get("customer_name"):
            info.append(f"Name: {session['customer_name']}")
        if session.get("customer_phone"):
            info.append(f"Phone: {session['customer_phone']}")
        if session.get("customer_address"):
            info.append(f"Address: {session['customer_address']}")
        if session.get("delivery_type"):
            info.append(f"Delivery Type: {session['delivery_type']}")

        return "\n".join(info) if info else "No customer info collected yet."

    def build_prompt(self, message: str, session: Dict[str, Any], 
                     menu_items: List[Dict[str, Any]]) -> str:
        """Build the complete prompt for the AI model."""

        language = self.detect_language(message)
        session["session_language"] = language

        prompt = self.SYSTEM_PROMPT.format(
            session_state=json.dumps(session, indent=2),
            menu_items=self.format_menu_for_prompt(menu_items),
            order_items=self.format_order_items(session.get("order_items", [])),
            customer_info=self.format_customer_info(session),
            order_status=session.get("order_status", "takingorder")
        )

        if language == "roman_urdu":
            prompt += "\n\n⚠️ IMPORTANT: The customer is writing in Roman Urdu. Reply in Roman Urdu only."
        else:
            prompt += "\n\n⚠️ IMPORTANT: The customer is writing in English. Reply in English only."

        prompt += f"\n\nCustomer Message: {message}\n\nYour Response:"

        return prompt

    async def generate_response(self, message: str, session: Dict[str, Any],
                                menu_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate AI response for a customer message."""

        prompt = self.build_prompt(message, session, menu_items)

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.api_url,
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.7,
                            "num_predict": 300
                        }
                    },
                    timeout=30.0
                )

                if response.status_code == 200:
                    result = response.json()
                    ai_text = result.get("response", "")

                    intents = self._extract_intents(ai_text, message)

                    return {
                        "response": ai_text.strip(),
                        "language": session.get("session_language", "english"),
                        "intents": intents,
                        "success": True
                    }
                else:
                    return {
                        "response": self._get_fallback_response(session.get("session_language", "english")),
                        "language": session.get("session_language", "english"),
                        "intents": {},
                        "success": False,
                        "error": f"HTTP {response.status_code}"
                    }

        except Exception as e:
            return {
                "response": self._get_fallback_response(session.get("session_language", "english")),
                "language": session.get("session_language", "english"),
                "intents": {},
                "success": False,
                "error": str(e)
            }

    def _extract_intents(self, ai_text: str, original_message: str) -> Dict[str, Any]:
        """Extract actionable intents from AI response."""
        intents = {}
        text_lower = (ai_text + " " + original_message).lower()

        order_keywords = ["order", "order karna", "mangwana", "chahta hun", "chahti hun", "leni hai", "lena hai"]
        if any(kw in text_lower for kw in order_keywords):
            intents["want_to_order"] = True

        menu_keywords = ["menu", "khana", "items", "list", "kya hai", "available"]
        if any(kw in text_lower for kw in menu_keywords):
            intents["view_menu"] = True

        if "delivery" in text_lower or "ghar" in text_lower or "pohancha" in text_lower:
            intents["delivery"] = True

        if "pickup" in text_lower or "lunga" in text_lower or "lungi" in text_lower or "aa jao" in text_lower:
            intents["pickup"] = True

        payment_keywords = ["payment", "pay", "jazzcash", "easypaisa", "cash", "paisa", "pay karna"]
        if any(kw in text_lower for kw in payment_keywords):
            intents["payment"] = True

        status_keywords = ["status", "kahan hai", "ready", "time", "kitna time", "kab tak"]
        if any(kw in text_lower for kw in status_keywords):
            intents["check_status"] = True

        return intents

    def _get_fallback_response(self, language: str) -> str:
        """Get a fallback response when AI is unavailable."""
        if language == "roman_urdu":
            return ("Maaf kijiye, main abhi thoda busy hun. "
                    "Kuch der baad try karein ya restaurant se direct contact karein. "
                    "Shukriya! 🙏")
        else:
            return ("Sorry, I'm experiencing some technical difficulties right now. "
                    "Please try again in a moment or contact the restaurant directly. "
                    "Thank you for your patience! 🙏")

ai_agent = AIAgent()
