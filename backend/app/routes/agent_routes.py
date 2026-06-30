from fastapi import APIRouter
from pydantic import BaseModel
from app.agent.appointment_agent import (
    handle_message,
    get_sessions,
    reset_session,
    reset_all_sessions
)
from app.agent.booking_store import list_appointments
from app.services.sarvam_tts_service import generate_speech
from app.agent.clinic_faq import load_clinic_data, get_clinic_summary, save_clinic_data

router = APIRouter()


class AgentTextRequest(BaseModel):
    message: str
    caller_phone: str = "unknown"
    session_id: str = "default"

class AgentVoiceRequest(BaseModel):
    message: str
    caller_phone: str = "unknown"
    session_id: str = "default"
    language_code: str = "hi-IN"

@router.post("/agent/text")
def agent_text(data: AgentTextRequest):
    result = handle_message(
        message=data.message,
        caller_phone=data.caller_phone,
        session_id=data.session_id
    )
    return result

@router.post("/agent/text-audio")
def agent_text_audio(data: AgentVoiceRequest):
    result = handle_message(
        message=data.message,
        caller_phone=data.caller_phone,
        session_id=data.session_id
    )

    reply_text = result.get("reply", "")

    audio_result = generate_speech(
        text=reply_text,
        language_code=data.language_code
    )

    return {
        "agent_result": result,
        "audio_result": audio_result
    }

@router.get("/appointments")
def get_appointments():
    return {
        "appointments": list_appointments()
    }

@router.get("/clinic/data")
def get_clinic_data():
    return load_clinic_data()


@router.get("/clinic/summary")
def get_clinic_summary_api():
    return {
        "summary": get_clinic_summary()
    }

@router.put("/clinic/data")
def update_clinic_data(data: dict):
    updated = save_clinic_data(data)
    return {
        "message": "Clinic data updated successfully",
        "clinic_data": updated
    }

@router.get("/sessions")
def view_sessions():
    return {
        "sessions": get_sessions()
    }


@router.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    deleted = reset_session(session_id)

    if deleted:
        return {
            "message": f"Session {session_id} deleted successfully"
        }

    return {
        "message": f"Session {session_id} not found"
    }


@router.delete("/sessions")
def delete_all_sessions():
    reset_all_sessions()
    return {
        "message": "All sessions cleared successfully"
    }