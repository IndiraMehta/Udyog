import json
from pathlib import Path
from datetime import datetime
from uuid import uuid4

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CALL_LOG_FILE = DATA_DIR / "call_logs.json"


def _load_call_logs():
    if not CALL_LOG_FILE.exists():
        return []

    with open(CALL_LOG_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def _save_call_logs(logs):
    with open(CALL_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=2, ensure_ascii=False)


def save_call_log(data: dict):
    logs = _load_call_logs()

    log = {
        "call_id": str(uuid4())[:8],
        "caller_phone": data.get("caller_phone", "unknown"),
        "session_id": data.get("session_id", "unknown"),
        "patient_transcript": data.get("patient_transcript", ""),
        "agent_reply": data.get("agent_reply", ""),
        "intent": data.get("intent", "unknown"),
        "status": data.get("status", "unknown"),
        "input_audio": data.get("input_audio", ""),
        "output_audio": data.get("output_audio", ""),
        "created_at": datetime.now().isoformat()
    }

    logs.append(log)
    _save_call_logs(logs)

    return log


def list_call_logs():
    return _load_call_logs()