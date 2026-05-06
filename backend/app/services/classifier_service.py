from typing import Optional, Dict, Any
from transformers import pipeline
import re
import os
import logging
from app.services.evidence_extractor import extract_evidence

logger = logging.getLogger(__name__)

# Violation categories and their multilingual trigger phrases
VIOLATION_LABELS = {
    "WAGE_THEFT": "unpaid or underpaid wages, salary not given",
    "FORCED_OVERTIME": "forced to work extra hours without pay or consent",
    "VERBAL_ABUSE": "supervisor harassment, verbal abuse, threats",
    "CONTRACT_VIOLATION": "no written contract, verbal only agreement",
    "ILLEGAL_DEDUCTION": "unlawful salary cuts, illegal PF or fine deduction",
}

# Flat list of labels for the classifier
LABELS = list(VIOLATION_LABELS.keys())
LABEL_DESCRIPTIONS = list(VIOLATION_LABELS.values())

# Confidence thresholds
# Defaults are tuned for real microphone input in noisy environments.
# Clean studio audio with large-v3 may allow stricter values.
# Override via env vars without touching code:
#   THREADGUARD_HIGH_THRESHOLD=0.85  THREADGUARD_MEDIUM_THRESHOLD=0.60
HIGH_CONFIDENCE_THRESHOLD   = float(os.getenv("THREADGUARD_HIGH_THRESHOLD",   "0.82"))
MEDIUM_CONFIDENCE_THRESHOLD = float(os.getenv("THREADGUARD_MEDIUM_THRESHOLD", "0.65"))

_classifier = None


def get_classifier():
    """
    Return the (cached) zero-shot classifier.
    On first call the ~1.6 GB model is downloaded & loaded.
    Subsequent calls return the cached instance instantly.
    """
    global _classifier
    if _classifier is None:
        logger.info("[Classifier] Loading facebook/bart-large-mnli … (this can take 30–90 s on first run)")
        _classifier = pipeline(
            "zero-shot-classification",
            model="facebook/bart-large-mnli",
        )
        logger.info("[Classifier] facebook/bart-large-mnli loaded and ready.")
    return _classifier


def preload_classifier():
    """Eagerly load the classifier at startup (call from lifespan/startup event)."""
    get_classifier()


def classify_violation(transcript: str) -> Dict[str, Any]:
    """
    Classify the transcript into a violation category.
    Returns a structured result with violation type, confidence, evidence, and severity.
    """
    if not transcript or not transcript.strip():
        return {
            "violation_detected": False,
            "reason": "Empty transcript",
        }

    classifier = get_classifier()
    result = classifier(transcript, LABEL_DESCRIPTIONS, multi_label=False)

    # Map description back to violation code
    top_label_desc = result["labels"][0]
    top_confidence = result["scores"][0]

    # Find the violation code for the top label
    violation_code = None
    for code, desc in VIOLATION_LABELS.items():
        if desc == top_label_desc:
            violation_code = code
            break

    if top_confidence < MEDIUM_CONFIDENCE_THRESHOLD:
        return {
            "violation_detected": False,
            "category": violation_code,
            "confidence": round(top_confidence, 4),
            "reason": "Confidence below threshold — ask worker to clarify",
        }

    severity = _get_severity(violation_code, top_confidence)
    evidence = extract_evidence(transcript, violation_code)

    return {
        "violation_detected": True,
        "category": violation_code,
        "confidence": round(top_confidence, 4),
        "evidence": evidence,
        "severity": severity,
    }


def _get_severity(category: Optional[str], confidence: float) -> str:
    HIGH_SEVERITY_CATEGORIES = {"WAGE_THEFT", "FORCED_OVERTIME", "ILLEGAL_DEDUCTION"}
    if confidence >= HIGH_CONFIDENCE_THRESHOLD and category in HIGH_SEVERITY_CATEGORIES:
        return "HIGH"
    elif confidence >= MEDIUM_CONFIDENCE_THRESHOLD:
        return "MEDIUM"
    return "LOW"
