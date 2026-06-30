from typing import Optional
from fastapi import APIRouter, Query, Body
from fastapi.responses import PlainTextResponse

from app.config import get_settings
from app.services.whatsapp_service import parse_whatsapp_text, send_whatsapp_text
from app.agent.appointment_agent import handle_message

router = APIRouter()
settings = get_settings()


@router.get("/whatsapp/webhook")
def verify_whatsapp_webhook(
    hub_mode: Optional[str] = Query(default=None, alias="hub.mode"),
    hub_verify_token: Optional[str] = Query(default=None, alias="hub.verify_token"),
    hub_challenge: Optional[str] = Query(default=None, alias="hub.challenge")
):
    if hub_mode == "subscribe" and hub_verify_token == settings.meta_verify_token:
        return PlainTextResponse(hub_challenge or "")

    return PlainTextResponse("Verification failed", status_code=403)


@router.post("/whatsapp/webhook")
def receive_whatsapp_message(payload: dict = Body(...)):
    parsed = parse_whatsapp_text(payload)

    if not parsed:
        return {
            "status": "ignored",
            "reason": "no message found"
        }

    customer_number = parsed.get("from")
    message_type = parsed.get("type")
    user_text = parsed.get("text")

    if message_type != "text" or not user_text:
        if customer_number:
            send_whatsapp_text(
                customer_number,
                "Sorry, currently I can understand text messages only."
            )

        return {
            "status": "unsupported",
            "message_type": message_type
        }

    agent_result = handle_message(
        message=user_text,
        caller_phone=customer_number,
        session_id=customer_number
    )

    reply = agent_result.get("reply", "Sorry, I could not understand that.")

    whatsapp_result = send_whatsapp_text(
        to_number=customer_number,
        message=reply
    )

    return {
        "status": "success",
        "customer_number": customer_number,
        "patient_message": user_text,
        "agent_result": agent_result,
        "whatsapp_result": whatsapp_result
    }


@router.post("/whatsapp/test-send")
def test_send_whatsapp(to_number: str, message: str):
    return send_whatsapp_text(to_number, message)