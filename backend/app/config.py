import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()


class Settings:
    app_name: str = os.getenv("APP_NAME", "Clinic Sarvam Appointment Agent")
    env: str = os.getenv("ENV", "development")

    sarvam_api_key: str = os.getenv("SARVAM_API_KEY", "")
    sarvam_chat_url: str = os.getenv(
        "SARVAM_CHAT_URL",
        "https://api.sarvam.ai/v1/chat/completions"
    )
    sarvam_stt_url: str = os.getenv(
        "SARVAM_STT_URL",
        "https://api.sarvam.ai/speech-to-text"
    )
    sarvam_tts_url: str = os.getenv(
        "SARVAM_TTS_URL",
        "https://api.sarvam.ai/text-to-speech"
    )
    sarvam_chat_model: str = os.getenv("SARVAM_CHAT_MODEL", "sarvam-30b")
    
    meta_verify_token: str = os.getenv("META_VERIFY_TOKEN", "clinic_verify_token_123")
    meta_whatsapp_token: str = os.getenv("META_WHATSAPP_TOKEN", "")
    meta_phone_number_id: str = os.getenv("META_PHONE_NUMBER_ID", "")
    meta_api_version: str = os.getenv("META_API_VERSION", "v22.0")
    twilio_account_sid: str = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    twilio_auth_token: str = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    public_base_url: str = os.getenv("PUBLIC_BASE_URL", "").strip()
    

@lru_cache
def get_settings():
    return Settings()