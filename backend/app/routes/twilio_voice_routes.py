from fastapi import APIRouter, Request
from fastapi.responses import Response
from twilio.twiml.voice_response import VoiceResponse, Gather

from app.config import get_settings
from app.agent.appointment_agent import handle_message

router = APIRouter()
settings = get_settings()


def xml_response(response: VoiceResponse):
    return Response(
        content=str(response),
        media_type="application/xml"
    )


def process_url():
    base_url = settings.public_base_url.rstrip("/")

    if base_url:
        return f"{base_url}/api/twilio/voice/process-speech"

    return "/api/twilio/voice/process-speech"


def add_speech_gather(response: VoiceResponse, text: str):
    gather = Gather(
        input="speech",
        action=process_url(),
        method="POST",
        language="hi-IN",
        speech_timeout="auto",
        timeout=6
    )

    gather.say(text)
    response.append(gather)

    return response


@router.post("/twilio/voice/incoming-call")
async def incoming_call(request: Request):
    form = await request.form()
    data = dict(form)

    print("========== TWILIO VOICE CALL STARTED ==========")
    print("CALL DATA:", data)

    response = VoiceResponse()

    add_speech_gather(
        response,
        "Namaste. Demo Health Clinic mein aapka swagat hai. Appointment ya clinic information ke liye boliye."
    )

    response.say("Mujhe aapki awaaz sunai nahi di. Kripya dobara call karein.")

    return xml_response(response)


@router.post("/twilio/voice/process-speech")
async def process_speech(request: Request):
    form = await request.form()
    data = dict(form)

    print("========== TWILIO VOICE SPEECH RECEIVED ==========")
    print("SPEECH DATA:", data)

    caller = data.get("From", "unknown")
    speech_text = data.get("SpeechResult", "").strip()

    response = VoiceResponse()

    if not speech_text:
        add_speech_gather(
            response,
            "Mujhe aapki baat samajh nahi aayi. Kripya phir se boliye."
        )
        response.say("Dhanyavaad.")
        return xml_response(response)

    print("CALLER:", caller)
    print("SPEECH TEXT:", speech_text)

    agent_result = handle_message(
        message=speech_text,
        caller_phone=caller,
        session_id=f"voice_{caller}"
    )

    reply = agent_result.get(
        "reply",
        "Sorry, main samajh nahi paya. Kripya dobara boliye."
    )

    print("AGENT REPLY:", reply)

    add_speech_gather(
        response,
        reply + " Aap aur kya help chahte hain?"
    )

    response.say("Dhanyavaad. Call karne ke liye shukriya.")

    return xml_response(response)