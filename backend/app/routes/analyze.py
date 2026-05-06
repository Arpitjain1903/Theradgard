from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.services.classifier_service import classify_violation

router = APIRouter()


class TranscriptRequest(BaseModel):
    transcript: str
    language: Optional[str] = None


@router.post("/analyze")
async def analyze_transcript(req: TranscriptRequest):
    """
    Takes a transcript → returns a structured violation report.
    
    Output schema:
    {
      "violation_detected": bool,
      "category": str,
      "confidence": float,
      "evidence": { ... },
      "severity": "HIGH" | "MEDIUM" | "LOW"
    }
    """
    if not req.transcript or not req.transcript.strip():
        raise HTTPException(status_code=400, detail="Transcript cannot be empty")

    try:
        result = classify_violation(req.transcript)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
