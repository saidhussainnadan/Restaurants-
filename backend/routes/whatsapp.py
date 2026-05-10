"""
WhatsApp Webhook Routes - Handle incoming messages from Meta Cloud API
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from typing import Optional
from sqlalchemy import func

from backend.schemas import WhatsAppMessage, WhatsAppResponse
from fastapi import BackgroundTasks
from backend.services.whatsapp_service import whatsapp_service
from backend.services.session_manager import session_manager
from backend.services.voice_service import voice_service
from backend.services.payment_service import payment_service
from ai_agent.agent import ai_agent
from database.models import Restaurant, MenuItem, Order, OrderItem, Payment, db
from fastapi import Query


router = APIRouter(prefix="/api/whatsapp", tags=["WhatsApp"])

VERIFY_TOKEN = "mywebhooksecret123"

def normalize_phone(num: str) -> str:
    """Remove +, spaces, dashes. Keep only digits."""
    if not num:
        return ""
    return num.replace("+", "").replace(" ", "").replace("-", "")


@router.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    """Verify webhook with Meta (required for setup)."""
    
    print(f"🔍 Meta sent token: '{hub_verify_token}'")
    print(f"🔍 Expected token: '{VERIFY_TOKEN}'")
    print(f"🔍 Match: {hub_verify_token == VERIFY_TOKEN}")
    
    if hub_mode == "subscribe" and hub_verify_token == VERIFY_TOKEN:
        print(f"✅ Verified! Returning challenge: {hub_challenge}")
        return int(hub_challenge)
    
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook")
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db_session: Session = Depends(db.get_session)
):
    """Receive and process incoming WhatsApp messages."""

    body = await request.json()
    message_data = whatsapp_service.process_webhook(body)

    if not message_data or "error" in message_data:
        return {"status": "ignored"}

    # Return 200 immediately to stop Meta retries
    background_tasks.add_task(_process_message, message_data, db_session)
    
    return {"status": "received"}

    
async def _process_message(message_data: dict, db_session: Session):
    """Process an incoming WhatsApp message."""

    from_number = message_data["from_number"]
    to_number = message_data["to_number"]
    msg_type = message_data["message_type"]

    # DEBUG LOGGING
    print(f"\n{'='*60}")
    print(f"📩 NEW MESSAGE")
    print(f"   From (customer): {from_number}")
    print(f"   To (business):   {to_number}")
    print(f"   Type: {msg_type}")
    all_restaurants = db_session.query(Restaurant).all()
    print(f"   Restaurants: {[(r.name, r.whatsapp_number) for r in all_restaurants]}")
    print(f"{'='*60}\n")

    # Normalize numbers
    to_norm = normalize_phone(to_number)
    from_norm = normalize_phone(from_number)

    # Find restaurant
    restaurant = db_session.query(Restaurant).filter(
        func.replace(func.replace(Restaurant.whatsapp_number, "+", ""), " ", "") == to_norm
    ).first()

    if not restaurant:
        restaurant = db_session.query(Restaurant).filter(
            func.replace(func.replace(Restaurant.whatsapp_number, "+", ""), " ", "") == from_norm
        ).first()

    if not restaurant:
        print(f"❌ No restaurant found for {to_number} or {from_number}")
        await whatsapp_service.send_text_message(
            from_number,
            "Sorry, this number is not registered with any restaurant in our system."
        )
        return

    print(f"✅ Found restaurant: {restaurant.name}")

    session = session_manager.get_session(restaurant.id, from_number)

    # Handle voice messages
    if msg_type in ["audio", "voice"]:
        media_id = message_data.get("media_id")
        if media_id:
            audio_bytes = await whatsapp_service.download_media(media_id)
            if audio_bytes:
                stt_result = await voice_service.speech_to_text(
                    audio_bytes, 
                    message_data.get("mime_type", "audio/ogg")
                )
                if stt_result["success"]:
                    message_text = stt_result["text"]
                else:
                    await whatsapp_service.send_text_message(
                        from_number,
                        "Sorry, I couldn't understand your voice message. Please try again or send a text message."
                    )
                    return
            else:
                message_text = "[Voice message - could not download]"
        else:
            message_text = "[Voice message]"
    else:
        message_text = message_data.get("body", "")

    # Get menu
    menu_items = db_session.query(MenuItem).filter(
        MenuItem.restaurant_id == restaurant.id,
        MenuItem.is_available == True
    ).all()

    menu_data = [
        {
            "id": item.id,
            "name": item.name,
            "description": item.description,
            "price": item.price,
            "category": item.category,
            "is_available": item.is_available
        }
        for item in menu_items
    ]

    # Handle interactive (menu button tap) FIRST
    if msg_type == "interactive" and "selected_id" in message_data:
        selected_id = message_data["selected_id"].replace("item_", "")
        try:
            item_id = int(selected_id)
            menu_item = db_session.query(MenuItem).filter(MenuItem.id == item_id).first()
            if menu_item:
                session_manager.add_order_item(
                    restaurant.id, from_number,
                    item_id, menu_item.name, menu_item.price, 1
                )
                session = session_manager.get_session(restaurant.id, from_number)
                reply = f"✅ Added {menu_item.name}!\nCurrent total: Rs. {session['subtotal']:.2f}"
                await whatsapp_service.send_text_message(from_number, reply)
                session_manager.update_session(restaurant.id, from_number, session)
                return
        except ValueError:
            pass

    # AI response for text/voice
    ai_result = await ai_agent.generate_response(
        message=message_text,
        session=session,
        menu_items=menu_data
    )

    print(f"🤖 AI Result: {ai_result}")  # <-- ADD THIS
    print(f"🤖 AI Result type: {type(ai_result)}")


    intents = ai_result.get("intents", {})

    # View menu intent
    if intents.get("view_menu"):
        await whatsapp_service.send_interactive_menu(
            to_number=from_number,
            header=f"{restaurant.name} Menu",
            body="Here are our available items. Select one to add to your order:",
            items=menu_data[:10]
        )
        session_manager.update_session(restaurant.id, from_number, session)
        return

    # Payment intent
    if intents.get("payment"):
        session = session_manager.get_session(restaurant.id, from_number)
        if session.get("order_items"):
            payment_methods = ["JazzCash", "EasyPaisa", "Cash on Delivery"]
            await whatsapp_service.send_quick_replies(
                from_number,
                f"Your order total is Rs. {session['subtotal']:.2f}. Please select a payment method:",
                payment_methods
            )
            session_manager.update_session(restaurant.id, from_number, session)
            return

    # Send AI response
    response_text = ai_result.get("response") or ai_result.get("text") or ai_result.get("message")
    if response_text:
        await whatsapp_service.send_text_message(from_number, response_text)
    else:
        await whatsapp_service.send_text_message(
            from_number,
            "Sorry, I'm having trouble processing your request. Please try again."
        )

    session_manager.update_session(restaurant.id, from_number, session)

@router.post("/send-message")
async def send_manual_message(
    to_number: str,
    message: str,
    current_user = None
):
    """Send a manual message (for testing/admin)."""
    result = await whatsapp_service.send_text_message(to_number, message)
    return result
