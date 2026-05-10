"""
WhatsApp Service - Meta Cloud API Integration
"""
import httpx
from typing import Dict, Any, Optional, List
import os
import requests
import httpx


class WhatsAppService:
    """Service for interacting with Meta WhatsApp Cloud API."""

    def __init__(self):
        self.base_url = "https://graph.facebook.com/v18.0"
        
        # Load from environment variables (or .env file)
        self.phone_number_id = os.getenv("META_PHONE_NUMBER_ID", "")
        self.access_token = os.getenv("META_ACCESS_TOKEN", "")
        
        # Debug: show what we loaded (mask token for safety)
        print(f"📞 WhatsApp Service initialized")
        print(f"   Phone Number ID: {self.phone_number_id}")
        print(f"   Token loaded: {'YES (' + self.access_token[:15] + '...)' if self.access_token else 'NO - EMPTY!'}")

        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

    async def send_text_message(self, to_number: str, message: str) -> Dict[str, Any]:
        """Send a text message via WhatsApp."""
        url = f"{self.base_url}/{self.phone_number_id}/messages"
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to_number,
            "type": "text",
            "text": {"body": message, "preview_url": False}
        }

        print(f"📤 META API URL: {url}")
        print(f"📤 META API Headers: {self.headers}")
        print(f"📤 META API Payload: {payload}")

        try:
            # Use synchronous requests in async context
            response = requests.post(url, headers=self.headers, json=payload, timeout=30)
            
            print(f"📤 META API Response Status: {response.status_code}")
            print(f"📤 META API Response Body: {response.text[:500]}")
            
            if response.status_code == 200:
                return {"success": True, "message_id": response.json().get("messages", [{}])[0].get("id"), "response": response.json()}
            else:
                return {"success": False, "error": response.text, "status_code": response.status_code}
        except Exception as e:
            print(f"❌ META API Exception: {e}")
            import traceback
            traceback.print_exc()
            return {"success": False, "error": str(e)}



    async def send_voice_message(self, to_number: str, audio_url: str) -> Dict[str, Any]:
        """Send a voice message via WhatsApp."""
        url = f"{self.base_url}/{self.phone_number_id}/messages"
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to_number,
            "type": "audio",
            "audio": {"link": audio_url}
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=self.headers, json=payload, timeout=30.0)
                return {"success": response.status_code == 200, "response": response.json() if response.status_code == 200 else response.text}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def send_interactive_menu(self, to_number: str, header: str, body: str, items: List[Dict[str, str]]) -> Dict[str, Any]:
        """Send an interactive list menu."""
        url = f"{self.base_url}/{self.phone_number_id}/messages"

        rows = []
        for idx, item in enumerate(items):
            rows.append({
                "id": f"item_{item.get('id', idx)}",
                "title": item.get("name", "Item")[:24],
                "description": f"Rs. {item.get('price', 0)}"[:72]
            })

        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to_number,
            "type": "interactive",
            "interactive": {
                "type": "list",
                "header": {"type": "text", "text": header[:60]},
                "body": {"text": body[:1024]},
                "footer": {"text": "Select an item to add to your order"},
                "action": {
                    "button": "View Menu",
                    "sections": [{"title": "Menu Items", "rows": rows}]
                }
            }
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=self.headers, json=payload, timeout=30.0)
                return {"success": response.status_code == 200, "response": response.json() if response.status_code == 200 else response.text}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def send_quick_replies(self, to_number: str, message: str, buttons: List[str]) -> Dict[str, Any]:
        """Send message with quick reply buttons."""
        url = f"{self.base_url}/{self.phone_number_id}/messages"

        reply_buttons = []
        for idx, btn in enumerate(buttons[:3]):
            reply_buttons.append({
                "type": "reply",
                "reply": {"id": f"btn_{idx}", "title": btn[:20]}
            })

        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to_number,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": message[:1024]},
                "action": {"buttons": reply_buttons}
            }
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=self.headers, json=payload, timeout=30.0)
                return {"success": response.status_code == 200, "response": response.json() if response.status_code == 200 else response.text}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def process_webhook(self, webhook_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process incoming WhatsApp webhook data."""
        try:
            entry = webhook_data.get("entry", [{}])[0]
            changes = entry.get("changes", [{}])[0]
            value = changes.get("value", {})

            if "messages" not in value:
                return None

            message = value["messages"][0]
            from_number = message.get("from")
            to_number = value.get("metadata", {}).get("display_phone_number")
            msg_type = message.get("type", "text")

            result = {
                "from_number": from_number,
                "to_number": to_number,
                "message_type": msg_type,
                "message_id": message.get("id"),
                "timestamp": message.get("timestamp"),
                "raw": message
            }

            if msg_type == "text":
                result["body"] = message.get("text", {}).get("body", "")
            elif msg_type == "audio" or msg_type == "voice":
                audio = message.get("audio", {})
                result["media_id"] = audio.get("id")
                result["mime_type"] = audio.get("mime_type")
                result["body"] = "[Voice Message]"
            elif msg_type == "image":
                image = message.get("image", {})
                result["media_id"] = image.get("id")
                result["caption"] = image.get("caption", "")
                result["body"] = result["caption"] or "[Image]"
            elif msg_type == "interactive":
                interactive = message.get("interactive", {})
                if "list_reply" in interactive:
                    result["body"] = interactive["list_reply"].get("title", "")
                    result["selected_id"] = interactive["list_reply"].get("id", "")
                elif "button_reply" in interactive:
                    result["body"] = interactive["button_reply"].get("title", "")
                    result["selected_id"] = interactive["button_reply"].get("id", "")
            elif msg_type == "location":
                location = message.get("location", {})
                result["latitude"] = location.get("latitude")
                result["longitude"] = location.get("longitude")
                result["address"] = location.get("address", "")
                result["body"] = f"[Location: {location.get('name', 'Unknown')}]"

            return result

        except Exception as e:
            return {"error": str(e), "raw": webhook_data}

    def verify_webhook(self, mode: str, token: str, challenge: str, verify_token: str) -> Optional[str]:
        """Verify webhook subscription from Meta."""
        if mode == "subscribe" and token == verify_token:
            return challenge
        return None

    async def download_media(self, media_id: str) -> Optional[bytes]:
        """Download media file from WhatsApp."""
        url = f"{self.base_url}/{media_id}"
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=self.headers, timeout=30.0)
                if response.status_code == 200:
                    return response.content
        except Exception:
            pass
        return None

whatsapp_service = WhatsAppService()
