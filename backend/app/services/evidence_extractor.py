import re
from typing import Dict, Any, Optional, List
from dateutil import parser as date_parser

# ─── Optional fuzzy matching (rapidfuzz) ─────────────────────────────────────
# If rapidfuzz is installed we use it for Whisper-variant matching.
# If not, we fall back to pure-regex (still much better than before).
try:
    from rapidfuzz import fuzz
    _FUZZY_AVAILABLE = True
except ImportError:
    _FUZZY_AVAILABLE = False

# ─── Fuzzy seed phrases ───────────────────────────────────────────────────────
# Each tuple is (canonical_phrase, minimum_similarity_score).
# rapidfuzz.fuzz.partial_ratio is used so substring matches score well.
THREAT_SEEDS = [
    ("naukri jaayegi", 78),
    ("naukri jayegi", 78),
    ("naukri jaegi", 78),
    ("naukri chali jaayegi", 78),
    ("naukri se nikal", 80),
    ("job se nikal", 80),
    ("warna naukri", 80),
    ("job fire", 82),
    ("dhamki di", 80),
    ("dhamki diya", 80),
]

AMOUNT_SEEDS = [
    ("paise nahi mile", 80),
    ("paise nahi diye", 80),
    ("tankhah nahi", 80),
    ("salary nahi", 80),
    ("vetan nahi", 80),
]


def _fuzzy_match(text: str, seeds: List[tuple]) -> Optional[str]:
    """
    Return the first seed phrase whose partial_ratio similarity ≥ threshold,
    or None if no match.  Falls back to None if rapidfuzz not installed.
    """
    if not _FUZZY_AVAILABLE:
        return None
    text_lower = text.lower()
    for phrase, threshold in seeds:
        score = fuzz.partial_ratio(phrase, text_lower)
        if score >= threshold:
            return phrase
    return None


# ─── Regex patterns ───────────────────────────────────────────────────────────
# Each pattern lists multiple alternate spellings Whisper commonly produces.

# Rupee amounts
AMOUNT_PATTERNS = [
    r'₹\s*[\d,]+',
    r'[\d,]+\s*(?:rupay[ae]h?|rs\.?|rupees?)',
    r'\d+\s*(?:hajar|hazar|hazaar|lakh|thousand)',
    r'\d+\s*din ke paise',
    r'\d+\s*din(?:\s+ke)?\s+(?:paise|tankhah|vetan)',
]

# Date / time references — captures both English and common Hindi transliterations
DATE_PATTERNS = [
    r'\b(?:is|pichle?|agle)\s+(?:hafte|hapta|mahine?|maheene?|saal|baras)\b',
    r'\b(?:last|this|next)\s+(?:week|month|year)\b',
    r'\d{1,2}[\/\-]\d{1,2}(?:[\/\-]\d{2,4})?',
    r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b',
    r'\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\b',
]

# Threat phrases — expanded with Whisper spelling variants
THREAT_PATTERNS = [
    # naukri + removal verb (covers naukri se nikal, naukari se nikal, etc.)
    r'naukr[iy]i?\s+(?:se\s+)?(?:nikal|kaat|kaatna|hatao|hata)',
    # naukri jaayegi / jayegi / jaegi / ja'egi
    r'naukr[iy]i?\s+(?:chali\s+)?ja[aey]e?g[iy]',
    # warna + naukri
    r'warna\s+naukr[iy]i?',
    # job-based
    r'job\s+(?:se\s+)?(?:nikal|fire|remove|chali)',
    # conditional threat pattern ("agar … nahi … toh")
    r'(?:agar|if)\s+.{0,50}(?:nahi|nahi kiya|not)\b.{0,30}(?:toh|then)',
    # English keywords
    r'\bthreaten(?:ed)?\b',
    r'\bthreat\b',
    # Hindi keywords
    r'\bdhamki\b',
    r'nahi\s+(?:kiya|karo|ruka)\s+toh',
]

# Supervisor / authority mentions
NAME_PATTERNS = [
    r'\b(?:manager|supervisor|malik|saab|sahib|sir|madam|boss|foreman)\b',
    r'(?:ne|ne\s+kaha|bola)\s+[A-Z][a-z]+',
]


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _find_first_match(text: str, patterns: List[str]) -> Optional[str]:
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0).strip()
    return None


def _find_all_matches(text: str, patterns: List[str]) -> List[str]:
    results = []
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        results.extend(matches)
    return list(set(results))


def _extract_quote(text: str, max_len: int = 120) -> str:
    """Return the full transcript as the evidence quote (truncated)."""
    return text[:max_len] + ("..." if len(text) > max_len else "")


def _detect_threat(text: str) -> bool:
    """Combine regex + fuzzy matching for threat detection."""
    if _find_first_match(text, THREAT_PATTERNS):
        return True
    if _fuzzy_match(text, THREAT_SEEDS):
        return True
    return False


def _detect_amount(text: str) -> Optional[str]:
    """Combine regex + fuzzy matching for amount mentions."""
    regex_hit = _find_first_match(text, AMOUNT_PATTERNS)
    if regex_hit:
        return regex_hit
    return _fuzzy_match(text, AMOUNT_SEEDS)


# ─── Public API ───────────────────────────────────────────────────────────────

def extract_evidence(transcript: str, violation_category: str) -> Dict[str, Any]:
    """
    Extract structured evidence from the transcript.
    Uses both regex patterns (with Whisper spelling alternates) and optional
    rapidfuzz fuzzy matching to tolerate audio-quality variation.

    Returns: dates, amounts, threats, supervisor mentions, verbatim quote.
    """
    evidence: Dict[str, Any] = {
        "amount_mentioned": _detect_amount(transcript),
        "date_mentioned":   _find_first_match(transcript, DATE_PATTERNS),
        "threat_detected":  _detect_threat(transcript),
        "supervisor_mentioned": bool(_find_first_match(transcript, NAME_PATTERNS)),
        "quote":            _extract_quote(transcript),
        "fuzzy_matching":   _FUZZY_AVAILABLE,
    }

    # Category-specific enrichment
    if violation_category == "WAGE_THEFT":
        evidence["days_unpaid"] = _extract_days_unpaid(transcript)
    elif violation_category == "ILLEGAL_DEDUCTION":
        evidence["deduction_type"] = _extract_deduction_type(transcript)

    return evidence


def _extract_days_unpaid(text: str) -> Optional[str]:
    # Matches "3 din", "teen din", etc.
    match = re.search(r'(\d+)\s*din', text, re.IGNORECASE)
    if match:
        return f"{match.group(1)} din"
    return None


def _extract_deduction_type(text: str) -> Optional[str]:
    deduction_keywords = {
        "PF":  r'\bpf\b|provident\s+fund',
        "Fine": r'\bfine\b|jhurmana|jurmana|jurmaana',
        "ESI":  r'\besi\b|employee\s+state\s+insurance',
    }
    for label, pattern in deduction_keywords.items():
        if re.search(pattern, text, re.IGNORECASE):
            return label
    return None
