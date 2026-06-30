import base64
import requests
from pathlib import Path
from uuid import uuid4
from app.config import get_settings

settings = get_settings()

BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = BASE_DIR / "data" / "audio"


def _extract_audio_base64(data: dict):
    if data.get("audio"):
        return data["audio"]

    if data.get("audio_content"):
        return data["audio_content"]

    if data.get("audioContent"):
        return data["audioContent"]

    if data.get("audios") and isinstance(data["audios"], list):
        return data["audios"][0]

    if data.get("data") and isinstance(data["data"], dict):
        nested = data["data"]
        return (
            nested.get("audio")
            or nested.get("audio_content")
            or nested.get("audioContent")
        )

    return None


def generate_speech(text: str, language_code: str = "hi-IN"):
    if not settings.sarvam_api_key:
        return {
            "success": False,
            "message": "Sarvam API key missing"
        }

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    headers = {
        "api-subscription-key": settings.sarvam_api_key,
        "Content-Type": "application/json"
    }

    payload = {
        "text": text,
        "target_language_code": language_code,
        "speaker": "shubh",
        "model": "bulbul:v3",
        "speech_sample_rate": 24000,
        "output_audio_codec": "wav"
    }

    try:
        response = requests.post(
            settings.sarvam_tts_url,
            headers=headers,
            json=payload,
            timeout=30
        )

        if response.status_code >= 400:
            return {
                "success": False,
                "message": f"Sarvam TTS error {response.status_code}",
                "details": response.text
            }
        data = response.json()

        audio_base64 = _extract_audio_base64(data)

        if not audio_base64:
            return {
                "success": False,
                "message": "Sarvam TTS response received but audio not found",
                "raw_response": data
            }

        audio_bytes = base64.b64decode(audio_base64)

        filename = f"speech_{str(uuid4())[:8]}.wav"
        file_path = AUDIO_DIR / filename

        with open(file_path, "wb") as f:
            f.write(audio_bytes)

        return {
            "success": True,
            "audio_file": str(file_path),
            "filename": filename
        }

    except Exception as e:
        return {
            "success": False,
            "message": f"Sarvam TTS error: {str(e)}"
        }