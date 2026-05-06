import uuid
import re
import unicodedata
from typing import Dict, Any

# ─── Devanagari digit normalization ──────────────────────────────────────────
# Whisper may transcribe spoken Hindi numbers using Devanagari digits (०–९).
# Standard \d in Python does NOT match them; we normalize to ASCII first.
_DEVANAGARI_DIGIT_MAP = str.maketrans("०१२३४५६७८९", "0123456789")


def _normalize_digits(text: str) -> str:
    """
    Translate Devanagari digits (०–९) to their ASCII equivalents (0–9)
    and apply Unicode NFC normalization for consistency.
    """
    text = unicodedata.normalize("NFC", text)
    return text.translate(_DEVANAGARI_DIGIT_MAP)


# ─── PII Strip Patterns ───────────────────────────────────────────────────────

# Indian mobile numbers: 10-digit starting with 6-9
PHONE_PATTERN = re.compile(r'\b[6-9]\d{9}\b')

# Aadhaar number: 12 digits, optionally space/hyphen-separated in groups of 4
AADHAAR_PATTERN = re.compile(r'\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b')

# Common name-introduction phrases (English & transliterated Hindi)
NAME_PREFIX_PATTERN = re.compile(
    r'\b(?:mera naam|my name is|main|I am|mujhe kehte hain)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
    re.IGNORECASE
)

# Email addresses
EMAIL_PATTERN = re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}')

# GPS coordinates
GPS_PATTERN = re.compile(r'\b\d{1,3}\.\d+,\s*\d{1,3}\.\d+\b')


def generate_case_id() -> str:
    """Generate a short, untraceable UUID-based case ID. 8 hex chars = 4.3B combinations."""
    short = uuid.uuid4().hex[:8].upper()
    return f"TG-{short}"


def strip_pii(text: str) -> str:
    """
    Remove PII from text before any storage or logging.

    Steps:
    1. Normalize Devanagari digits → ASCII so phone/Aadhaar patterns fire on
       numbers spoken/transcribed in Hindi numerals (०, १, …).
    2. Strip phone numbers, Aadhaar, emails, GPS coordinates.
    """
    # Step 1: digit normalization (catches Devanagari-digit Aadhaar/phone)
    text = _normalize_digits(text)

    # Step 2: PII pattern removal
    text = PHONE_PATTERN.sub("[PHONE_REDACTED]", text)
    text = AADHAAR_PATTERN.sub("[AADHAAR_REDACTED]", text)
    text = EMAIL_PATTERN.sub("[EMAIL_REDACTED]", text)
    text = GPS_PATTERN.sub("[LOCATION_REDACTED]", text)
    return text


def build_anonymous_record(
    case_id: str,
    violation_type: str,
    district: str,
    evidence: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Build the minimal, anonymized record that may be stored or logged.
    NO worker name, phone, or precise location is included.
    """
    import datetime
    return {
        "case_id":          case_id,
        "violation_type":   violation_type,
        "district":         district,        # district-level only, never GPS
        "timestamp":        datetime.datetime.utcnow().isoformat() + "Z",
        "status":           "PENDING_REVIEW",
        "threat_detected":  evidence.get("threat_detected", False),
        "amount_mentioned": evidence.get("amount_mentioned"),  # no PII
    }
