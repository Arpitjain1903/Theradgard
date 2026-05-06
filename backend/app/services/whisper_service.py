import whisper
import os
import torch
import logging

logger = logging.getLogger(__name__)

# ── GPU / model selection ─────────────────────────────────────────────────────
# large-v3 is required for >85% accuracy on Hindi / Tamil / Kannada.
# On CPU-only machines it is very slow; we fall back to "medium" which still
# hits ~80 % for Hindi but keeps inference <30 s on modern CPUs.
# Override at runtime via env var: WHISPER_MODEL=base|small|medium|large-v3

def _select_model_size() -> str:
    env_override = os.getenv("WHISPER_MODEL", "").strip()
    if env_override:
        logger.info(f"[Whisper] Model overridden via WHISPER_MODEL env: {env_override}")
        return env_override

    if torch.cuda.is_available():
        vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
        logger.info(f"[Whisper] GPU detected: {torch.cuda.get_device_name(0)}, VRAM={vram_gb:.1f}GB")
        # large-v3 needs ~10 GB VRAM; fall back to medium if tight
        if vram_gb >= 9:
            return "large-v3"
        else:
            logger.warning(
                f"[Whisper] VRAM {vram_gb:.1f}GB < 9 GB — using 'medium' model. "
                "Set WHISPER_MODEL=large-v3 to force full model."
            )
            return "medium"
    else:
        logger.warning(
            "[Whisper] No CUDA GPU found — running on CPU. "
            "Using 'medium' model for a balance of speed/accuracy. "
            "Expect ~70–80% Hindi accuracy; for >85% set WHISPER_MODEL=large-v3 and use a GPU."
        )
        return "medium"


_MODEL_SIZE: str = _select_model_size()
_model = None


def get_model():
    """Return the (cached) Whisper model, loading it on first call."""
    global _model
    if _model is None:
        logger.info(f"[Whisper] Loading model '{_MODEL_SIZE}' …")
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _model = whisper.load_model(_MODEL_SIZE, device=device)
        logger.info(f"[Whisper] Model '{_MODEL_SIZE}' loaded on {device.upper()}.")
    return _model


def preload_model():
    """Eagerly load the model at startup (call from lifespan/startup event)."""
    get_model()


def transcribe_audio(file_path: str) -> dict:
    """
    Transcribe the audio using Whisper.
    Detects language automatically.
    Raises FileNotFoundError if the audio file is missing.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    model = get_model()
    result = model.transcribe(file_path)

    return {
        "text": result["text"].strip(),
        "language": result.get("language", "unknown"),
        "model_used": _MODEL_SIZE,
    }
