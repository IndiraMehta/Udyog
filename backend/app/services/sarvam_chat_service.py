import requests
from app.config import get_settings

settings = get_settings()


def _extract_reply(data: dict):
    choice = data.get("choices", [{}])[0]
    message = choice.get("message", {})

    content = message.get("content")

    if isinstance(content, str) and content.strip():
        return content.strip()

    return None


def generate_sarvam_reply(user_message: str, clinic_context: str):
    if not settings.sarvam_api_key:
        return {
            "success": False,
            "reply": "Sarvam API key is missing. Please add SARVAM_API_KEY in .env"
        }

    system_prompt = f"""
You are a clinic appointment booking assistant.

Use the clinic information below:
{clinic_context}

Rules:
- Reply directly to the patient.
- Do not explain your thinking.
- Do not write analysis.
- Keep answer short, polite, and phone-call friendly.
- Reply in the same language as patient.
- Do not give medical diagnosis.
- If patient wants appointment, ask for missing details: name, age, problem, date, time.
"""

    headers = {
        "api-subscription-key": settings.sarvam_api_key,
        "Content-Type": "application/json"
    }

    payload = {
    "model": settings.sarvam_chat_model,
    "messages": [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": user_message
        }
    ],
    "temperature": 0.1,
    "max_tokens": 300,
    "reasoning_effort": None
}

    try:
        response = requests.post(
            settings.sarvam_chat_url,
            headers=headers,
            json=payload,
            timeout=30
        )

        response.raise_for_status()
        data = response.json()

        reply = _extract_reply(data)

        if not reply:
            finish_reason = data.get("choices", [{}])[0].get("finish_reason")
            return {
                "success": False,
                "reply": f"Sarvam returned empty final reply. finish_reason={finish_reason}",
                "raw_response": data
            }

        return {
            "success": True,
            "reply": reply
        }

    except Exception as e:
        return {
            "success": False,
            "reply": f"Sarvam API error: {str(e)}"
        }