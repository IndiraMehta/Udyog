import json
import base64
import wave
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.agent.appointment_agent import handle_message
from app.services.sarvam_stt_service import transcribe_audio
from app.services.sarvam_tts_service import generate_speech

router = APIRouter()

AUDIO_DIR = Path("app/data/audio")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_RATE = 8000
SAMPLE_WIDTH = 2
CHANNELS = 1
BYTES_PER_SECOND = SAMPLE_RATE * SAMPLE_WIDTH * CHANNELS

PROCESS_SECONDS = 3
PROCESS_BYTES = BYTES_PER_SECOND * PROCESS_SECONDS


def save_pcm_as_wav(pcm_bytes: bytes):
    filename = f"exotel_chunk_{uuid4().hex[:8]}.wav"
    file_path = AUDIO_DIR / filename

    with wave.open(str(file_path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(8000)
        wav_file.writeframes(pcm_bytes)

    return str(file_path)


def samples_to_pcm(samples):
    out = bytearray()

    for sample in samples:
        sample = max(-32768, min(32767, int(sample)))
        out.extend(sample.to_bytes(2, byteorder="little", signed=True))

    return bytes(out)


def wav_to_exotel_pcm(wav_path: str):
    with wave.open(wav_path, "rb") as wav_file:
        channels = wav_file.getnchannels()
        sample_width = wav_file.getsampwidth()
        frame_rate = wav_file.getframerate()
        frames = wav_file.readframes(wav_file.getnframes())

    samples = []

    if sample_width == 2:
        for i in range(0, len(frames), 2):
            samples.append(int.from_bytes(frames[i:i + 2], "little", signed=True))

    elif sample_width == 1:
        for b in frames:
            samples.append((b - 128) * 256)

    else:
        raise ValueError(f"Unsupported sample width: {sample_width}")

    if channels > 1:
        mono = []
        for i in range(0, len(samples), channels):
            group = samples[i:i + channels]
            mono.append(sum(group) // len(group))
        samples = mono

    if frame_rate != 8000:
        ratio = frame_rate / 8000
        resampled = []
        pos = 0.0

        while int(pos) < len(samples):
            resampled.append(samples[int(pos)])
            pos += ratio

        samples = resampled

    pcm = samples_to_pcm(samples)

    usable_len = (len(pcm) // 320) * 320
    return pcm[:usable_len]


async def send_audio_to_exotel(websocket: WebSocket, stream_sid: str, pcm_bytes: bytes):
    chunk_size = 3200  # 100ms audio at 16-bit 8kHz mono

    for i in range(0, len(pcm_bytes), chunk_size):
        chunk = pcm_bytes[i:i + chunk_size]

        usable_len = (len(chunk) // 320) * 320
        chunk = chunk[:usable_len]

        if not chunk:
            continue

        payload = base64.b64encode(chunk).decode("utf-8")

        message = {
            "event": "media",
            "stream_sid": stream_sid,
            "media": {
                "payload": payload
            }
        }

        await websocket.send_text(json.dumps(message))

    mark_message = {
        "event": "mark",
        "stream_sid": stream_sid,
        "mark": {
            "name": "ai-reply-finished"
        }
    }

    await websocket.send_text(json.dumps(mark_message))

    print("EXOTEL AI AUDIO SENT WITH MARK")

async def process_audio_and_reply(websocket: WebSocket, pcm_bytes: bytes, stream_sid: str, caller: str):
    wav_file = save_pcm_as_wav(pcm_bytes)
    print("LIVE CHUNK SAVED:", wav_file)

    stt_result = transcribe_audio(wav_file, language_code="hi-IN")
    print("SARVAM LIVE STT RESULT:", stt_result)

    if not stt_result.get("success"):
        return

    transcript = stt_result["transcript"]
    print("LIVE TRANSCRIPT:", transcript)

    agent_result = handle_message(
        message=transcript,
        caller_phone=caller,
        session_id=f"exotel_{caller}"
    )

    reply_text = agent_result.get("reply", "Sorry, main samajh nahi paya.")
    print("SARVAM AGENT REPLY:", reply_text)

    tts_result = generate_speech(
        text=reply_text,
        language_code="hi-IN"
    )

    print("SARVAM TTS RESULT:", tts_result)

    if not tts_result.get("success"):
        return

    reply_wav = tts_result["audio_file"]
    reply_pcm = wav_to_exotel_pcm(reply_wav)

    await send_audio_to_exotel(websocket, stream_sid, reply_pcm)


@router.websocket("/exotel/voicebot/ws")
async def exotel_voicebot_ws(websocket: WebSocket):
    await websocket.accept()

    print("========== EXOTEL VOICEBOT CONNECTED ==========")

    audio_buffer = b""
    stream_sid = None
    caller = "unknown"
    is_processing = False
    ai_playing = False

    try:
        while True:
            message = await websocket.receive_text()
            data = json.loads(message)

            event = data.get("event")
            print("EXOTEL EVENT:", event)

            if event == "connected":
                print("Connected to Exotel Voicebot")

            elif event == "start":
                stream_sid = (
                    data.get("stream_sid")
                    or data.get("streamSid")
                    or data.get("stream sid")
                    or data.get("start", {}).get("stream_sid")
                    or data.get("start", {}).get("streamSid")
                    or data.get("start", {}).get("stream sid")
                )

                start_data = data.get("start", {})
                caller = (
                    start_data.get("from")
                    or start_data.get("caller")
                    or start_data.get("caller_id")
                    or "unknown"
                )

                print("CALL STARTED")
                print("STREAM SID:", stream_sid)
                print("CALLER:", caller)

            elif event == "media":
                payload = data.get("media", {}).get("payload", "")

                if payload and not ai_playing:
                    audio_bytes = base64.b64decode(payload)
                    audio_buffer += audio_bytes
                print("Audio buffer bytes:", len(audio_buffer))

                if stream_sid and len(audio_buffer) >= PROCESS_BYTES and not is_processing and not ai_playing:
                    is_processing = True

                    chunk = audio_buffer[:PROCESS_BYTES]
                    audio_buffer = b""

                    try:
                        ai_playing = True
                        await process_audio_and_reply(
                            websocket=websocket,
                            pcm_bytes=chunk,
                            stream_sid=stream_sid,
                            caller=caller
                        )
                    finally:
                        is_processing = False

            elif event == "dtmf":
                print("DTMF received:", data)
            elif event == "mark":
                print("EXOTEL MARK RECEIVED:", data)
                ai_playing = False
                audio_buffer = b""
            elif event == "stop":
                print("Call stopped")
                break

    except WebSocketDisconnect:
        print("========== EXOTEL VOICEBOT DISCONNECTED ==========")