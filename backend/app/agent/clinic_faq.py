import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

CLINIC_DATA_FILE = DATA_DIR / "clinic_data.json"


def load_clinic_data():
    with open(CLINIC_DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def get_clinic_summary():
    data = load_clinic_data()

    doctors = []
    for name, info in data.get("doctor_schedule", {}).items():
        doctors.append(
            f"{name} ({info['department']}) is available on "
            f"{info['available_days']} from {info['available_time']}."
        )

    reports = []
    for test, timing in data.get("report_generation", {}).items():
        reports.append(f"{test}: {timing}")

    summary = f"""
Clinic Name: {data.get("clinic_name")}
Timings: {data.get("clinic_timings")}
Address: {data.get("address")}
Contact: {data.get("contact_number")}

Fees:
General Consultation: ₹{data.get("fees", {}).get("general_consultation")}
Specialist Consultation: ₹{data.get("fees", {}).get("specialist_consultation")}

Doctors:
{chr(10).join(doctors)}

Report Generation:
{chr(10).join(reports)}
"""

    return summary.strip()

def save_clinic_data(data: dict):
    with open(CLINIC_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return data