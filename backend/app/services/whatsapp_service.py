import requests
from app.config import get_settings

settings = get_settings()


def send_whatsapp_text(to_number: str, message: str):
    if not settings.meta_whatsapp_token or not settings.meta_phone_number_id:
        return {
            "success": False,
            "message": "Meta WhatsApp token or phone number ID missing"
        }

    url = (
        f"https://graph.facebook.com/"
        f"{settings.meta_api_version}/"
        f"{settings.meta_phone_number_id}/messages"
    )

    headers = {
        "Authorization": f"Bearer {settings.meta_whatsapp_token}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {
            "body": message
        }
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=30
        )

        if response.status_code >= 400:
            return {
                "success": False,
                "status_code": response.status_code,
                "details": response.text
            }

        return {
            "success": True,
            "response": response.json()
        }

    except Exception as e:
        return {
            "success": False,
            "message": str(e)
        }


def parse_whatsapp_text(payload: dict):
    try:
        entry = payload.get("entry", [])[0]
        change = entry.get("changes", [])[0]
        value = change.get("value", {})

        if "messages" not in value:
            return None

        message = value["messages"][0]
        sender = message.get("from")
        msg_type = message.get("type")

        if msg_type != "text":
            return {
                "from": sender,
                "type": msg_type,
                "text": None
            }

        text = message.get("text", {}).get("body")

        return {
            "from": sender,
            "type": "text",
            "text": text
        }

    except Exception:
        return None