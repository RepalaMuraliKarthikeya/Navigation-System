from contextlib import asynccontextmanager
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.config.config import get_settings
from backend.app.utils.logging import setup_logging, get_logger

# Retrieve configuration settings
settings = get_settings()

# Initialize application-wide logging
setup_logging(level=settings.LOG_LEVEL)
logger = get_logger("backend.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages the startup and shutdown lifecycle events of the FastAPI application.
    """
    logger.info("Starting Enterprise Voice Intelligence Platform backend...")
    logger.info("Configuration: Host=%s, Port=%d, Debug=%s", settings.HOST, settings.PORT, settings.DEBUG)
    
    # Check if necessary API credentials are configured
    if not settings.has_openai_credentials:
        logger.warning("OPENAI_API_KEY is unset or default. LLM and RAG capabilities will be unavailable.")
    else:
        logger.info("OpenAI credentials detected.")

    if not settings.has_deepgram_credentials:
        logger.warning("DEEPGRAM_API_KEY is unset or default. Real-time transcription will be unavailable.")
    else:
        logger.info("Deepgram credentials detected.")

    if not settings.has_elevenlabs_credentials:
        logger.warning("ELEVENLABS_API_KEY is unset or default. Audio streaming synthesis will be unavailable.")
    else:
        logger.info("ElevenLabs credentials detected.")
        
    yield
    
    logger.info("Shutting down Enterprise Voice Intelligence Platform backend...")

# Create the FastAPI app
app = FastAPI(
    title="Enterprise Voice Intelligence Platform API",
    description="Real-time voice agent platform using WebSockets, Deepgram, LangGraph, GPT-4o, and ElevenLabs.",
    version="1.0.0",
    debug=settings.DEBUG,
    lifespan=lifespan
)

# Configure CORS for frontend access
# In production, specify actual frontend domains instead of "*"
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and include API routers
from backend.app.api.rag_endpoints import router as rag_router
app.include_router(rag_router, prefix="/api")

from backend.app.api.chat_endpoints import router as chat_router
app.include_router(chat_router, prefix="/api")

from backend.app.api.voice_endpoints import router as voice_router
app.include_router(voice_router, prefix="/api")

from backend.app.websocket.voice_socket import router as ws_router
app.include_router(ws_router, prefix="/api")

# Custom exception handler for generic errors to hide internals in production
@app.exception_handler(Exception)
async def global_exception_handler(request, exc: Exception):
    logger.error("Unhandled exception occurred on %s %s", request.method, request.url, exc_info=exc)
    
    # In debug mode, return details, otherwise generic message
    detail = str(exc) if settings.DEBUG else "Internal Server Error"
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": detail}
    )

@app.get("/", tags=["General"])
async def read_root():
    """
    Root endpoint offering simple server identity information.
    """
    return {
        "platform": "Enterprise Voice Intelligence Platform",
        "status": "Running",
        "version": "1.0.0",
        "api_docs_url": "/docs"
    }

@app.get("/health", tags=["General"])
async def health_check():
    """
    Health check endpoint for container orchestrators, load balancers, or monitoring agents.
    """
    return {
        "status": "healthy",
        "services": {
            "openai_configured": settings.has_openai_credentials,
            "deepgram_configured": settings.has_deepgram_credentials,
            "elevenlabs_configured": settings.has_elevenlabs_credentials
        }
    }
