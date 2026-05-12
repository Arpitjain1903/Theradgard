from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from pydantic import BaseModel
from typing import Optional
import os
import tempfile
import logging
from app.services.whisper_service import transcribe_audio
from app.services.classifier_service import classify_violation
from app.services.agent_service import run_agent
from app.utils.audio_converter import convert_to_wav
from app.routes.transcribe import _check_upload_size, _check_audio_duration
from app.db import insert_complaint, get_complaint

logger = logging.getLogger(__name__)

router = APIRouter()


class TextProcessRequest(BaseModel):
    text: str
    district: Optional[str] = "Unknown District"


class RouteComplaintRequest(BaseModel):
    complaintId: str
    type: str
    severity: str
    state: str
    district: Optional[str] = ""
    ngoName: str
    deptName: str
    lawReference: str
    submittedAt: str
    status: str = "processing"


@router.post("/agent/route")
async def route_complaint_frontend(req: RouteComplaintRequest):
    """
    Receives pre-routed complaint from the frontend form.
    Persists to SQLite and returns acknowledgment.
    Routing is already done client-side — no AI pipeline needed here.
    """
    try:
        insert_complaint({
            "complaintId":  req.complaintId,
            "type":         req.type,
            "description":  "",
            "severity":     req.severity,
            "state":        req.state,
            "district":     req.district or "",
            "pincode":      "",
            "ngoName":      req.ngoName,
            "ngoEmail":     "",
            "deptName":     req.deptName,
            "deptPhone":    "",
            "deptSamadhan": "",
            "lawReference": req.lawReference,
            "lang":         "EN",
            "submittedAt":  req.submittedAt,
            "status":       req.status,
        })
        logger.info(
            f"[ThreadGuard] Case {req.complaintId} saved — {req.type} in {req.state} "
            f"(Severity: {req.severity}) → NGO: {req.ngoName}"
        )
    except Exception as exc:
        logger.error(f"[ThreadGuard] DB write failed for {req.complaintId}: {exc}")
        # Don't 500 — frontend already has localStorage copy; log and ack
    return {"status": "received", "case_id": req.complaintId}


@router.get("/complaints/{case_id}")
async def get_complaint_status(case_id: str):
    """Look up a complaint by Case ID. Used by complaint_status.html for live polling."""
    record = get_complaint(case_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found")
    return record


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
        transcript_english = transcription.get("text_english", transcript_text)

        # Classify and run agent using the ENGLISH text so the classifier understands it
        classification = classify_violation(transcript_english)
        result = run_agent(
            transcript=transcript_english,
            classification=classification,
            district=district,
        )
        
        # Override the transcript in the result with the ORIGINAL NATIVE text
        # so the worker sees it in their friendly language in the dashboard.
        result["transcript"] = transcript_text
        result["transcript_english"] = transcript_english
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
