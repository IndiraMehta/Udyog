from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.agent_routes import router as agent_router
from app.routes.voice_routes import router as voice_router
from app.routes.whatsapp_routes import router as whatsapp_router
from app.routes.twilio_routes import router as twilio_router
from app.routes.twilio_voice_routes import router as twilio_voice_router
from app.routes.exotel_voice_routes import router as exotel_voice_router

app = FastAPI(
    title="Clinic Sarvam Appointment Agent",
    description="Sarvam-only clinic appointment booking voice agent trial",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agent_router, prefix="/api", tags=["Clinic Agent"])
app.include_router(voice_router, prefix="/api", tags=["Voice"])
app.include_router(whatsapp_router, prefix="/api", tags=["WhatsApp"])
app.include_router(twilio_router, prefix="/api", tags=["Twilio WhatsApp"])
app.include_router(twilio_voice_router, prefix="/api", tags=["Twilio Voice Call"])
app.include_router(exotel_voice_router, prefix="/api", tags=["Exotel Voicebot"])

@app.get("/")
def home():
    return {
        "message": "Clinic Sarvam Appointment Agent is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "clinic-sarvam-agent"
    }