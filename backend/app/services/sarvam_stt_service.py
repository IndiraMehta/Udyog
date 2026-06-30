import requests
from pathlib import Path
from app.config import get_settings

settings = get_settings()


def _extract_transcript(data: dict):
    if data.get("transcript"):
        return data["transcript"]

    if data.get("text"):
        return data["text"]

    if data.get("transcription"):
        return data["transcription"]

    if data.get("data") and isinstance(data["data"], dict):
        nested = data["data"]
        return nested.get("transcript") or nested.get("text") or nested.get("transcription")

    return None


def get_content_type(file_path: str):
    ext = Path(file_path).suffix.lower()

    if ext == ".wav":
        return "audio/wav"

    if ext == ".ogg":
        return "audio/ogg"

    if ext == ".mp3":
        return "audio/mpeg"

    if ext == ".m4a":
        return "audio/mp4"

    return "application/octet-stream"


def transcribe_audio(file_path: str, language_code: str = "hi-IN"):
    if not settings.sarvam_api_key:
        return {
            "success": False,
            "message": "Sarvam API key missing"
        }

    headers = {
        "api-subscription-key": settings.sarvam_api_key
    }

    try:
        with open(file_path, "rb") as audio_file:
            filename = Path(file_path).name
            content_type = get_content_type(file_path)

            files = {
                "file": (filename, audio_file, content_type)
            }

            data = {
                "language_code": language_code,
                "model": "saaras:v3",
                "mode": "transcribe"
            }

            response = requests.post(
                settings.sarvam_stt_url,
                headers=headers,
                files=files,
                data=data,
                timeout=60
            )

        if response.status_code >= 400:
            return {
                "success": False,
                "message": f"Sarvam STT error {response.status_code}",
                "details": response.text
            }

        result = response.json()
        transcript = _extract_transcript(result)

        if not transcript:
            return {
                "success": False,
                "message": "Sarvam STT response received but transcript not found",
                "raw_response": result
            }

        return {
            "success": True,
            "transcript": transcript,
            "raw_response": result
        }

    except Exception as e:
        return {
            "success": False,
            "message": f"Sarvam STT error: {str(e)}"
        }