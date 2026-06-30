import json
import re
import requests
from app.config import get_settings
from app.agent.clinic_faq import get_clinic_summary

settings = get_settings()


def _extract_json(text: str):
    if not text:
        return None

    text = text.strip()

    try:
        return json.loads(text)
    except Exception:
        pass

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            return None

    return None


def extract_appointment_details(user_message: str):
    if not settings.sarvam_api_key:
        return {
            "success": False,
            "message": "Sarvam API key missing"
        }

    clinic_context = get_clinic_summary()

    system_prompt = f"""
You are an information extraction engine for a clinic appointment booking agent.

Use this clinic information:
{clinic_context}

Extract structured data from the patient message.

Return ONLY valid JSON. No explanation. No markdown.

JSON format:
{{
  "intent": "book_appointment | doctor_availability | report_timing | clinic_timing | fees | address | general",
  "patient_name": null,
  "age": null,
  "problem": null,
  "date": null,
  "time": null,
  "doctor": null
}}

Rules:
- If patient wants appointment, intent = book_appointment.
- Extract Hindi, Hinglish, or English details.
- If a field is missing, keep it null.
- Do not invent details.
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
        "temperature": 0,
        "max_tokens": 500,
        "reasoning_effort": None
    }

    try:
        response = requests.post(
            settings.sarvam_chat_url,
            headers=headers,
            json=payload,
            timeout=30
        )

        if response.status_code >= 400:
            return {
                "success": False,
                "message": f"Sarvam extraction error {response.status_code}",
                "details": response.text
            }

        data = response.json()
        content = data["choices"][0]["message"]["content"]

        parsed = _extract_json(content)

        if not parsed:
            return {
                "success": False,
                "message": "Could not parse JSON from Sarvam",
                "raw_content": content,
                "raw_response": data
            }

        return {
            "success": True,
            "data": parsed
        }

    except Exception as e:
        return {
            "success": False,
            "message": str(e)
        }