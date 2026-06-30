import re
from app.agent.clinic_faq import load_clinic_data, get_clinic_summary
from app.services.sarvam_chat_service import generate_sarvam_reply
from app.agent.booking_store import create_appointment
from app.services.sarvam_extraction_service import extract_appointment_details

sessions = {}


REQUIRED_FIELDS = ["patient_name", "age", "problem", "date", "time"]


def detect_intent(message: str):
    msg = message.lower()

    if any(w in msg for w in [
        "appointment", "book", "booking", "doctor ko dikhana",
        "milna", "consult", "अपॉइंटमेंट", "बुक", "डॉक्टर से मिलना",
        "डॉक्टर को दिखाना", "नियुक्ति"
    ]):
        return "book_appointment"

    if any(w in msg for w in [
        "doctor", "available", "availability", "kab aayenge",
        "schedule", "डॉक्टर", "उपलब्ध", "कब आएंगे", "शेड्यूल"
    ]):
        return "doctor_availability"

    if any(w in msg for w in [
        "report", "reports", "test report", "blood test", "xray",
        "mri", "urine", "रिपोर्ट", "ब्लड टेस्ट", "एक्सरे", "एमआरआई",
        "यूरिन"
    ]):
        return "report_timing"

    if any(w in msg for w in [
        "timing", "time", "open", "close", "clinic kab",
        "kab khula", "समय", "टाइमिंग", "कब खुलता", "कब बंद"
    ]):
        return "clinic_timing"

    if any(w in msg for w in [
        "fee", "fees", "charge", "cost", "price", "kitna",
        "फीस", "चार्ज", "कितना", "खर्च"
    ]):
        return "fees"

    if any(w in msg for w in [
        "address", "location", "where", "kaha", "kidhar",
        "पता", "लोकेशन", "कहाँ", "किधर"
    ]):
        return "address"

    return "general"

def extract_details(message: str):
    msg = message.strip()
    low = msg.lower()
    data = {}

    name_match = re.search(
        r"(?:patient name|name|naam|नाम|मेरा नाम)\s*(?:is|hai|है|:)?\s*([a-zA-Z\u0900-\u097F ]+?)(?:,| age| उम्र| umar| problem| समस्या| दिक्कत|$)",
        msg,
        re.IGNORECASE
    )
    if name_match:
        data["patient_name"] = name_match.group(1).strip().title()

    age_match = re.search(
        r"(?:age|umar|उम्र|ऐज)\s*(?:is|hai|है|:)?\s*(\d{1,3})",
        msg,
        re.IGNORECASE
    )
    if age_match:
        data["age"] = age_match.group(1)

    problem_match = re.search(
        r"(?:problem|issue|symptom|dikkat|bimari|समस्या|दिक्कत|बीमारी|प्रॉब्लम)\s*(?:is|hai|है|:)?\s*([^,.।]+)",
        msg,
        re.IGNORECASE
    )
    if problem_match:
        data["problem"] = problem_match.group(1).strip()

    if "fever" in low or "bukhar" in low or "बुखार" in low:
        data["problem"] = "fever"
    elif "tooth" in low or "dant" in low or "dental" in low or "दांत" in low or "डेंटल" in low:
        data["problem"] = "dental problem"
    elif "skin" in low or "daag" in low or "rash" in low or "स्किन" in low or "दाग" in low:
        data["problem"] = "skin problem"

    if "tomorrow" in low or "kal" in low or "कल" in low:
        data["date"] = "tomorrow"
    elif "today" in low or "aaj" in low or "आज" in low:
        data["date"] = "today"

    if "morning" in low or "subah" in low or "सुबह" in low:
        data["time"] = "morning"
    elif "evening" in low or "shaam" in low or "शाम" in low:
        data["time"] = "evening"
    elif "afternoon" in low or "dopahar" in low or "दोपहर" in low:
        data["time"] = "afternoon"

    if "sharma" in low or "शर्मा" in low:
        data["doctor"] = "Dr. Sharma"
    elif "mehta" in low or "मेहता" in low:
        data["doctor"] = "Dr. Mehta"
    elif "khan" in low or "खान" in low:
        data["doctor"] = "Dr. Khan"

    return data

def get_missing_fields(data: dict):
    missing = []
    for field in REQUIRED_FIELDS:
        if not data.get(field):
            missing.append(field)
    return missing


def ask_for_missing(missing):
    readable = {
        "patient_name": "patient ka naam",
        "age": "patient ki age",
        "problem": "problem ya symptoms",
        "date": "appointment date",
        "time": "preferred time"
    }

    needed = [readable[x] for x in missing]

    return "Appointment book karne ke liye please " + ", ".join(needed) + " bata dijiye."


def answer_faq(intent: str, message: str):
    data = load_clinic_data()
    msg = message.lower()

    if intent == "clinic_timing":
        return f"Clinic timings are {data['clinic_timings']}."

    if intent == "address":
        return f"Clinic address is {data['address']}."

    if intent == "fees":
        return (
            f"General consultation fee is ₹{data['fees']['general_consultation']} "
            f"and specialist consultation fee is ₹{data['fees']['specialist_consultation']}."
        )

    if intent == "doctor_availability":
        schedules = []
        for doctor, info in data["doctor_schedule"].items():
            if doctor.lower().split(".")[-1].strip() in msg or "doctor" in msg:
                schedules.append(
                    f"{doctor}, {info['department']}, is available on "
                    f"{info['available_days']} from {info['available_time']}."
                )

        if schedules:
            return " ".join(schedules)

        return "Please tell me the doctor's name. Available doctors are Dr. Sharma, Dr. Mehta, and Dr. Khan."

    if intent == "report_timing":
        reports = data["report_generation"]

        if "blood" in msg:
            return f"Blood test report will be ready: {reports['blood_test']}."
        if "xray" in msg or "x-ray" in msg:
            return f"X-ray report will be ready: {reports['xray']}."
        if "mri" in msg:
            return f"MRI report will be ready: {reports['mri']}."
        if "urine" in msg:
            return f"Urine test report will be ready: {reports['urine_test']}."

        return (
            "Report timing depends on test type. Blood test is same day by 6 PM, "
            "X-ray within 2 hours, MRI next day, and urine test same day by 5 PM."
        )

    return "I can help with appointment booking, doctor availability, report timing, fees, and clinic address."

def detect_emergency(message: str):
    msg = message.lower()

    # Strong direct emergency words
    emergency_words = [
        "heart attack", "can't breathe", "cannot breathe",
        "unconscious", "bleeding", "accident",
        "हार्ट अटैक", "सांस नहीं", "सांस लेने में दिक्कत",
        "बेहोश", "खून", "एक्सीडेंट"
    ]

    if any(word in msg for word in emergency_words):
        return True

    # Chest pain can be written in many ways
    chest_words = ["chest", "सीना", "सीने"]
    pain_words = ["pain", "दर्द", "dard"]

    if any(c in msg for c in chest_words) and any(p in msg for p in pain_words):
        return True

    # Severe pain
    severe_words = ["bahut pain", "severe pain", "बहुत दर्द", "तेज दर्द"]
    if any(word in msg for word in severe_words):
        return True

    return False

def validate_doctor_slot(booking_data: dict):
    doctor = booking_data.get("doctor")
    time = str(booking_data.get("time", "")).lower()

    if not doctor:
        return {
            "valid": True,
            "message": "No specific doctor selected."
        }

    clinic_data = load_clinic_data()
    schedule = clinic_data.get("doctor_schedule", {})

    if doctor not in schedule:
        return {
            "valid": False,
            "message": f"{doctor} is not available in our clinic records."
        }

    doctor_time = schedule[doctor]["available_time"].lower()

    if "morning" in time:
        if "am" in doctor_time and ("11" in doctor_time or "10" in doctor_time or "9" in doctor_time):
            return {"valid": True, "message": "Slot is valid."}

    if "afternoon" in time:
        if "12" in doctor_time or "1" in doctor_time or "2" in doctor_time or "3" in doctor_time:
            return {"valid": True, "message": "Slot is valid."}

    if "evening" in time:
        if "4" in doctor_time or "5" in doctor_time or "6" in doctor_time or "7" in doctor_time:
            return {"valid": True, "message": "Slot is valid."}

    return {
        "valid": False,
        "message": (
            f"{doctor} is available on {schedule[doctor]['available_days']} "
            f"from {schedule[doctor]['available_time']}. Please choose a suitable time."
        )
    }

def validate_doctor_slot(booking_data: dict):
    doctor = booking_data.get("doctor")
    time = str(booking_data.get("time", "")).lower()

    if not doctor:
        return {
            "valid": True,
            "message": "No specific doctor selected."
        }

    clinic_data = load_clinic_data()
    schedule = clinic_data.get("doctor_schedule", {})

    if doctor not in schedule:
        return {
            "valid": False,
            "message": f"{doctor} is not available in our clinic records."
        }

    doctor_time = schedule[doctor]["available_time"].lower()

    if "morning" in time:
        if "am" in doctor_time and ("11" in doctor_time or "10" in doctor_time or "9" in doctor_time):
            return {"valid": True, "message": "Slot is valid."}

    if "afternoon" in time:
        if "12" in doctor_time or "1" in doctor_time or "2" in doctor_time or "3" in doctor_time:
            return {"valid": True, "message": "Slot is valid."}

    if "evening" in time:
        if "4" in doctor_time or "5" in doctor_time or "6" in doctor_time or "7" in doctor_time:
            return {"valid": True, "message": "Slot is valid."}

    return {
        "valid": False,
        "message": (
            f"{doctor} is available on {schedule[doctor]['available_days']} "
            f"from {schedule[doctor]['available_time']}. Please choose a suitable time."
        )
    }

def is_empty_value(value):
    if value is None:
        return True

    value = str(value).strip().lower()

    empty_values = [
        "",
        "unknown",
        "not specified",
        "none",
        "null",
        "n/a",
        "na"
    ]

    return value in empty_values


def has_booking_keywords(message: str):
    msg = message.lower()

    keywords = [
        "appointment book",
        "book appointment",
        "booking",
        "consultation book",
        "slot book",
        "अपॉइंटमेंट बुक",
        "बुक करना",
        "बुक कर",
        "डॉक्टर दिखाना"
    ]

    return any(word in msg for word in keywords)


def get_missing_fields(booking_data: dict):
    missing = []

    for field in REQUIRED_FIELDS:
        if field not in booking_data or is_empty_value(booking_data.get(field)):
            missing.append(field)

    return missing
def generate_patient_reply(message: str, status: str, data: dict):
    prompt = f"""
Patient message:
{message}

Current agent status:
{status}

Useful data:
{data}

Generate ONLY the final WhatsApp reply for the patient.

Rules:
- Reply as a polite clinic assistant.
- Reply in the same language as patient.
- Keep it short and natural for WhatsApp.
- Do not mention backend, JSON, code, status, or Sarvam.
- If details are missing, ask only for those missing details.
- If appointment is booked, confirm appointment with appointment ID, patient name, date and time.
- If emergency, advise immediate emergency help or nearest hospital.
- If slot is unavailable, explain available timing and ask for another slot.
"""

    sarvam_result = generate_sarvam_reply(
        user_message=prompt,
        clinic_context=get_clinic_summary()
    )

    if sarvam_result.get("success") and sarvam_result.get("reply"):
        return sarvam_result["reply"]

    return "Sorry, I am unable to respond right now. Please try again."

def handle_message(message: str, caller_phone: str = "unknown", session_id: str = "default"):
    if detect_emergency(message):
        reply = generate_patient_reply(
            message,
            "emergency",
            {
                "reason": "possible emergency symptoms"
            }
        )

        return {
            "intent": "emergency",
            "status": "human_handoff_required",
            "reply": reply,
            "reply_generated_by": "sarvam"
        }

    if session_id not in sessions:
        sessions[session_id] = {
            "booking_data": {},
            "active_flow": None
        }

    session = sessions[session_id]

    extraction_result = extract_appointment_details(message)

    ai_data = {}
    ai_extraction_used = False

    if extraction_result.get("success"):
        ai_data = extraction_result.get("data", {})
        ai_extraction_used = True

    ai_intent = ai_data.get("intent")
    local_intent = detect_intent(message)

    booking_active = session.get("active_flow") == "book_appointment"

    faq_intents = [
        "doctor_availability",
        "report_timing",
        "clinic_timing",
        "fees",
        "address"
    ]
    
    # If user asks a clinic question, answer it even during booking
    if local_intent in faq_intents:
        intent = local_intent
    
    elif ai_intent in faq_intents:
        intent = ai_intent
    
    # Booking continues only if user is giving booking details or asking to book
    elif booking_active:
        intent = "book_appointment"
    
    elif local_intent == "book_appointment" or has_booking_keywords(message):
        intent = "book_appointment"
    
    else:
        intent = local_intent
    if intent == "book_appointment":
        session["active_flow"] = "book_appointment"

        local_extracted = extract_details(message)
        final_extracted = {}

        for key in ["patient_name", "age", "problem", "date", "time", "doctor"]:
            if local_extracted.get(key):
                final_extracted[key] = local_extracted[key]

            if ai_data.get(key) and not is_empty_value(ai_data.get(key)):
                final_extracted[key] = ai_data[key]

        session["booking_data"].update(final_extracted)
        session["booking_data"]["phone"] = caller_phone

        missing = get_missing_fields(session["booking_data"])

        if missing:
            reply = generate_patient_reply(
                message,
                "collecting_details",
                {
                    "missing_fields": missing,
                    "extracted_data": session["booking_data"]
                }
            )

            return {
                "intent": "book_appointment",
                "status": "collecting_details",
                "missing_fields": missing,
                "extracted_data": session["booking_data"],
                "ai_extraction_used": ai_extraction_used,
                "reply": reply,
                "reply_generated_by": "sarvam"
            }

        slot_check = validate_doctor_slot(session["booking_data"])

        if not slot_check["valid"]:
            reply = generate_patient_reply(
                message,
                "slot_not_available",
                {
                    "extracted_data": session["booking_data"],
                    "slot_message": slot_check["message"]
                }
            )

            return {
                "intent": "book_appointment",
                "status": "slot_not_available",
                "extracted_data": session["booking_data"],
                "reply": reply,
                "reply_generated_by": "sarvam"
            }

        appointment = create_appointment(session["booking_data"])

        session["booking_data"] = {}
        session["active_flow"] = None

        reply = generate_patient_reply(
            message,
            "booked",
            {
                "appointment": appointment
            }
        )

        return {
            "intent": "book_appointment",
            "status": "booked",
            "appointment": appointment,
            "ai_extraction_used": ai_extraction_used,
            "reply": reply,
            "reply_generated_by": "sarvam"
        }

    sarvam_result = generate_sarvam_reply(
        user_message=message,
        clinic_context=get_clinic_summary()
    )

    if sarvam_result.get("success") and sarvam_result.get("reply"):
        reply = sarvam_result["reply"]
    else:
        reply = generate_patient_reply(
            message,
            "general",
            {
                "intent": intent
            }
        )

    return {
        "intent": intent,
        "status": "answered",
        "reply": reply,
        "ai_used": True,
        "ai_extraction_used": ai_extraction_used,
        "reply_generated_by": "sarvam"
    }

def get_sessions():
    return sessions


def reset_session(session_id: str):
    if session_id in sessions:
        del sessions[session_id]
        return True
    return False


def reset_all_sessions():
    sessions.clear()
    return True

