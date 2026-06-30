import requests
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Request
from fastapi.responses import Response
from twilio.twiml.messaging_response import MessagingResponse

from app.config import get_settings
from app.agent.appointment_agent import handle_message
from app.services.sarvam_stt_service import transcribe_audio

router = APIRouter()
settings = get_settings()

AUDIO_DIR = Path("app/data/audio")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def make_twiml(reply: str):
    twiml = MessagingResponse()
    twiml.message(reply)

    return Response(
        content=str(twiml),
        media_type="application/xml"
    )


def get_audio_extension(content_type: str):
    content_type = content_type.lower()

    if "ogg" in content_type:
        return ".ogg"
    if "mpeg" in content_type or "mp3" in content_type:
        return ".mp3"
    if "wav" in content_type:
        return ".wav"
    if "mp4" in content_type or "m4a" in content_type:
        return ".m4a"

    return ".ogg"


def download_twilio_media(media_url: str, content_type: str):
    if not settings.twilio_account_sid or not settings.twilio_auth_token:
        return {
            "success": False,
            "message": "Twilio Account SID or Auth Token missing"
        }

    try:
        response = requests.get(
            media_url,
            auth=(settings.twilio_account_sid, settings.twilio_auth_token),
            timeout=60
        )

        if response.status_code >= 400:
            return {
                "success": False,
                "message": f"Twilio media download failed {response.status_code}",
                "details": response.text
            }

        ext = get_audio_extension(content_type)
        filename = f"twilio_voice_{uuid4().hex[:8]}{ext}"
        file_path = AUDIO_DIR / filename

        with open(file_path, "wb") as f:
            f.write(response.content)

        return {
            "success": True,
            "file_path": str(file_path),
            "filename": filename
        }

    except Exception as e:
        return {
            "success": False,
            "message": str(e)
        }


@router.post("/twilio/whatsapp/webhook")
async def twilio_whatsapp_webhook(request: Request):
    form = await request.form()
    data = dict(form)

    print("========== TWILIO WHATSAPP WEBHOOK HIT ==========")
    print("FULL FORM DATA:", data)

    from_number = data.get("From", "")
    body = data.get("Body", "").strip()
    message_status = data.get("MessageStatus")
    message_type = data.get("MessageType", "")
    num_media = int(data.get("NumMedia", "0") or 0)

    if message_status:
        print("Ignoring Twilio status callback:", message_status)
        return Response(content="<Response></Response>", media_type="application/xml")

    if message_type == "audio" and num_media > 0:
        media_url = data.get("MediaUrl0")
        media_content_type = data.get("MediaContentType0", "audio/ogg")

        print("VOICE NOTE RECEIVED")
        print("MEDIA URL:", media_url)
        print("MEDIA TYPE:", media_content_type)

        download_result = download_twilio_media(media_url, media_content_type)

        if not download_result.get("success"):
            print("AUDIO DOWNLOAD FAILED:", download_result)
            return make_twiml("Sorry, voice note receive nahi ho paya. Please text message bhej dijiye.")

        print("AUDIO SAVED:", download_result["file_path"])

        stt_result = transcribe_audio(
            download_result["file_path"],
            language_code="hi-IN"
        )

        print("SARVAM STT RESULT:", stt_result)

        if not stt_result.get("success"):
            return make_twiml("Sorry, voice note samajh nahi paya. Please text message bhej dijiye.")

        body = stt_result["transcript"]

        print("VOICE TRANSCRIPT:", body)

    if not body:
        print("Ignoring empty WhatsApp message")
        return Response(content="<Response></Response>", media_type="application/xml")

    print("FROM:", from_number)
    print("BODY:", body)

    customer_number = from_number.replace("whatsapp:", "")

    agent_result = handle_message(
        message=body,
        caller_phone=customer_number,
        session_id=customer_number
    )

    reply = agent_result.get("reply", "Sorry, I could not understand that.")

    print("AGENT REPLY:", reply)

    return make_twiml(reply)