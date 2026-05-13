import logging
import threading
import os

# Add ffmpeg to PATH so pydub doesn't throw a warning when imported
os.environ["PATH"] += os.pathsep + r"C:\Users\arpit\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin"

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import transcribe, analyze, agent, auth
from app.db import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


# ── Startup: pre-load heavy models in a background thread so the server
#    accepts requests immediately and warms up concurrently. ─────────────────
def _preload_models():
    """Load Whisper and BART-MNLI in a background thread at startup."""
    from app.services.whisper_service import preload_model
    from app.services.classifier_service import preload_classifier

    logger.info("[Startup] Pre-loading Whisper model …")
    try:
        preload_model()
        logger.info("[Startup] Whisper model ready.")
    except Exception as exc:
        logger.error(f"[Startup] Whisper pre-load failed: {exc}")

    logger.info("[Startup] Pre-loading BART-MNLI classifier …")
    try:
        preload_classifier()
        logger.info("[Startup] BART-MNLI classifier ready.")
    except Exception as exc:
        logger.error(f"[Startup] Classifier pre-load failed: {exc}")

    logger.info("[Startup] All models warm — ready for requests.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialise SQLite schema (no-op if tables already exist)
    init_db()
    logger.info("[Startup] SQLite complaints.db ready.")
    # Background thread so uvicorn doesn't block on heavy model I/O
    t = threading.Thread(target=_preload_models, daemon=True)
    t.start()

    # Self-warmup: hit /api/warmup after models begin loading so the
    # classifier is fully initialised before the first real request.
    import asyncio as _asyncio

    async def _warmup():
        await _asyncio.sleep(2)
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                await client.post(
                    "http://localhost:8000/api/warmup",
                    timeout=30.0,
                )
            print("✅ ThreadGuard: Model warmed up")
        except Exception as e:
            print(f"⚠️  Warmup skipped: {e}")

    _asyncio.create_task(_warmup())
    yield
    # (shutdown — nothing to clean up for in-memory models)


app = FastAPI(
    title="ThreadGuard API",
    description="API for ThreadGuard garment worker rights platform",
    version="1.1.0",
    lifespan=lifespan,
)

# CORS config
# For demo: allow all origins so local file:// execution works
ALLOWED_ORIGINS = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(transcribe.router, prefix="/api")
app.include_router(analyze.router, prefix="/api")
app.include_router(agent.router, prefix="/api")
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])


@app.get("/")
def health_check():
    return {"status": "ok", "service": "ThreadGuard API"}


@app.get("/api/warmup")
def warmup():
    """
    Probe endpoint for load-balancers and demo warm-up scripts.
    Returns the readiness state of each heavy model.
    Call this after startup and wait until both models show ready=True
    before opening the dashboard to users.
    """
    from app.services.whisper_service import _model as _whisper_model
    from app.services.classifier_service import _classifier

    whisper_ready = _whisper_model is not None
    classifier_ready = _classifier is not None

    return {
        "status": "ready" if (whisper_ready and classifier_ready) else "warming_up",
        "models": {
            "whisper": {"ready": whisper_ready},
            "bart_mnli": {"ready": classifier_ready},
        },
    }
