import json
from pathlib import Path
from datetime import datetime
from uuid import uuid4

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

APPOINTMENTS_FILE = DATA_DIR / "appointments.json"


def _load_appointments():
    if not APPOINTMENTS_FILE.exists():
        return []

    with open(APPOINTMENTS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def _save_appointments(appointments):
    with open(APPOINTMENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(appointments, f, indent=2, ensure_ascii=False)


def create_appointment(data: dict):
    appointments = _load_appointments()

    appointment = {
        "appointment_id": str(uuid4())[:8],
        "patient_name": data.get("patient_name", "Unknown"),
        "age": data.get("age", "Unknown"),
        "phone": data.get("phone", "Unknown"),
        "doctor": data.get("doctor", "Not specified"),
        "date": data.get("date", "Not specified"),
        "time": data.get("time", "Not specified"),
        "problem": data.get("problem", "Not specified"),
        "status": "booked",
        "created_at": datetime.now().isoformat()
    }

    appointments.append(appointment)
    _save_appointments(appointments)

    return appointment


def list_appointments():
    return _load_appointments()