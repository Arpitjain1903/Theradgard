from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from pydantic import BaseModel
from typing import Optional
import os
import tempfile
from app.services.whisper_service import transcribe_audio
from app.services.classifier_service import classify_violation
from app.services.agent_service import run_agent
from app.utils.audio_converter import convert_to_wav
from app.routes.transcribe import _check_upload_size, _check_audio_duration

router = APIRouter()


class TextProcessRequest(BaseModel):
    text: str
    district: Optional[str] = "Unknown District"


@router.post("/agent/process/text")
async def process_text(req: TextProcessRequest):
    """
    Full pipeline from raw text transcript:
    text → classify → agent → complaint
    """
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    try:
        classification = classify_violation(req.text)
        result = run_agent(
            transcript=req.text,
            classification=classification,
            district=req.district,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agent/process/voice")
async def process_voice(
    file: UploadFile = File(...),
    district: str = Form(default="Unknown District"),
):
    """
    Full end-to-end pipeline from voice:
    audio → whisper → classify → agent → complaint
    Guards: file size ≤ 10 MB, duration ≤ 120 s.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")

    data = await file.read()

    # Guard 1: file size
    _check_upload_size(data, file.filename)

    suffix = os.path.splitext(file.filename)[1] or ".audio"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(data)
        temp_path = tmp.name

    wav_path = None
    try:
        wav_path = convert_to_wav(temp_path)

        # Guard 2: duration
        _check_audio_duration(wav_path)

        transcription = transcribe_audio(wav_path)
        transcript_text = transcription["text"]

        classification = classify_violation(transcript_text)
        result = run_agent(
            transcript=transcript_text,
            classification=classification,
            district=district,
        )
        result["transcript"] = transcript_text
        result["language_detected"] = transcription.get("language", "unknown")
        result["model_used"] = transcription.get("model_used", "unknown")
        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        for p in [temp_path, wav_path]:
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass
