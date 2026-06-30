from fastapi import UploadFile, File
from pathlib import Path
from uuid import uuid4
from app.services.sarvam_stt_service import transcribe_audio
from fastapi import APIRouter
from pydantic import BaseModel
from app.services.sarvam_tts_service import generate_speech
from app.agent.appointment_agent import handle_message
from app.services.sarvam_tts_service import generate_speech
from app.agent.call_log_store import save_call_log, list_call_logs

router = APIRouter()


class TTSRequest(BaseModel):
    text: str
    language_code: str = "hi-IN"


@router.post("/voice/tts")
def text_to_speech(data: TTSRequest):
    return generate_speech(
        text=data.text,
        language_code=data.language_code
    )
UPLOAD_DIR = Path("app/data/audio")


@router.post("/voice/stt")
async def speech_to_text(
    file: UploadFile = File(...),
    language_code: str = "hi-IN"
):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    filename = f"upload_{str(uuid4())[:8]}_{file.filename}"
    file_path = UPLOAD_DIR / filename

    with open(file_path, "wb") as f:
        f.write(await file.read())

    result = transcribe_audio(
        file_path=str(file_path),
        language_code=language_code
    )

    return {
        "uploaded_file": str(file_path),
        "stt_result": result
    }

@router.post("/voice/full-agent")
async def full_voice_agent(
    file: UploadFile = File(...),
    caller_phone: str = "unknown",
    session_id: str = "voice-session",
    language_code: str = "hi-IN"
):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    filename = f"call_{str(uuid4())[:8]}_{file.filename}"
    file_path = UPLOAD_DIR / filename

    with open(file_path, "wb") as f:
        f.write(await file.read())

    stt_result = transcribe_audio(
        file_path=str(file_path),
        language_code=language_code
    )

    if not stt_result.get("success"):
        return {
            "success": False,
            "step": "stt_failed",
            "stt_result": stt_result
        }

    transcript = stt_result["transcript"]

    agent_result = handle_message(
        message=transcript,
        caller_phone=caller_phone,
        session_id=session_id
    )

    reply_text = agent_result.get("reply", "")

    tts_result = generate_speech(
        text=reply_text,
        language_code=language_code
    )

    audio_url = None

    if tts_result.get("success") and tts_result.get("filename"):
        audio_url = f"http://127.0.0.1:8000/audio/{tts_result['filename']}"
    
    saved_log = save_call_log({
        "caller_phone": caller_phone,
        "session_id": session_id,
        "patient_transcript": transcript,
        "agent_reply": reply_text,
        "intent": agent_result.get("intent"),
        "status": agent_result.get("status"),
        "input_audio": str(file_path),
        "output_audio": tts_result.get("audio_file")
   })

    return {
        "success": True,
        "uploaded_audio": str(file_path),
        "patient_transcript": transcript,
        "agent_result": agent_result,
        "tts_result": tts_result,
        "audio_url": audio_url,
        "call_log": saved_log
    }
@router.get("/voice/call-logs")
def get_call_logs():
    return {
        "call_logs": list_call_logs()
    }