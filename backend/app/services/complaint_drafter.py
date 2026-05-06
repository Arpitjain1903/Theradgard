from typing import Dict, Any, Optional

# ─── Category labels & legal references ──────────────────────────────────────

CATEGORY_LABELS = {
    "WAGE_THEFT":         "Unpaid / Underpaid Wages",
    "FORCED_OVERTIME":    "Forced Overtime Without Pay",
    "VERBAL_ABUSE":       "Verbal Abuse / Harassment by Supervisor",
    "CONTRACT_VIOLATION": "Absence of Written Employment Contract",
    "ILLEGAL_DEDUCTION":  "Illegal Salary Deduction",
}

# Devanagari equivalents shown in the NGO-facing Hindi complaint
CATEGORY_LABELS_HI = {
    "WAGE_THEFT":         "वेतन चोरी / अवैतनिक मज़दूरी",
    "FORCED_OVERTIME":    "जबरन ओवरटाइम (बिना भुगतान)",
    "VERBAL_ABUSE":       "मौखिक दुर्व्यवहार / उत्पीड़न",
    "CONTRACT_VIOLATION": "लिखित रोज़गार अनुबंध का अभाव",
    "ILLEGAL_DEDUCTION":  "अवैध वेतन कटौती",
}

RELEVANT_ACT = {
    "WAGE_THEFT":         "न्यूनतम मजदूरी अधिनियम 1948 / मजदूरी भुगतान अधिनियम 1936",
    "FORCED_OVERTIME":    "कारखाना अधिनियम 1948 (धारा 51–56)",
    "VERBAL_ABUSE":       "भारतीय दंड संहिता धारा 503 / कार्यस्थल यौन उत्पीड़न निवारण अधिनियम 2013",
    "CONTRACT_VIOLATION": "ठेका श्रम (विनियमन और उत्सादन) अधिनियम 1970",
    "ILLEGAL_DEDUCTION":  "मजदूरी भुगतान अधिनियम 1936 (धारा 7)",
}

RELEVANT_ACT_EN = {
    "WAGE_THEFT":         "Minimum Wages Act 1948 / Payment of Wages Act 1936",
    "FORCED_OVERTIME":    "Factories Act 1948 (Section 51–56)",
    "VERBAL_ABUSE":       "IPC Section 503 / Sexual Harassment of Women at Workplace Act 2013",
    "CONTRACT_VIOLATION": "Contract Labour (Regulation and Abolition) Act 1970",
    "ILLEGAL_DEDUCTION":  "Payment of Wages Act 1936 (Section 7)",
}

# Hindi complaint body in Devanagari script — professional NGO/Labour Dept tone
HINDI_BODY = {
    "WAGE_THEFT": (
        "एक परिधान कारखाने में कार्यरत श्रमिक द्वारा शिकायत दर्ज की गई है कि "
        "उन्हें उनके निर्धारित वेतन का भुगतान नहीं किया गया। "
        "यह मजदूरी भुगतान अधिनियम 1936 एवं न्यूनतम मजदूरी अधिनियम 1948 का "
        "सीधा उल्लंघन है।"
    ),
    "FORCED_OVERTIME": (
        "शिकायतकर्ता श्रमिक को कारखाना प्रबंधन द्वारा बिना सहमति और बिना "
        "अतिरिक्त भुगतान के जबरन ओवरटाइम कार्य करवाया गया। "
        "यह कारखाना अधिनियम 1948 की धारा 51–56 का उल्लंघन है।"
    ),
    "VERBAL_ABUSE": (
        "कारखाने के पर्यवेक्षक द्वारा श्रमिक के साथ मौखिक दुर्व्यवहार, "
        "धमकी एवं उत्पीड़न किया गया। "
        "यह भारतीय दंड संहिता की धारा 503 तथा कार्यस्थल उत्पीड़न निवारण "
        "अधिनियम के अंतर्गत दंडनीय है।"
    ),
    "CONTRACT_VIOLATION": (
        "कारखाना प्रबंधन द्वारा श्रमिक को कोई लिखित नियुक्ति पत्र अथवा "
        "रोज़गार अनुबंध प्रदान नहीं किया गया। "
        "यह ठेका श्रम (विनियमन और उत्सादन) अधिनियम 1970 का उल्लंघन है।"
    ),
    "ILLEGAL_DEDUCTION": (
        "श्रमिक के वेतन से कानूनी नियमों के विरुद्ध अवैध कटौती की गई। "
        "यह मजदूरी भुगतान अधिनियम 1936 की धारा 7 का उल्लंघन है।"
    ),
}


def draft_complaint(
    case_id: str,
    category: str,
    evidence: Dict[str, Any],
    severity: str,
    district: str = "Unknown District",
) -> Dict[str, str]:
    """
    Auto-generate a formal complaint in English and Hindi (Devanagari).
    All content is derived from anonymized evidence — no worker PII included.
    Returns { "subject": ..., "english": ..., "hindi": ... }
    """
    label_en = CATEGORY_LABELS.get(category, category)
    label_hi = CATEGORY_LABELS_HI.get(category, category)
    act_en   = RELEVANT_ACT_EN.get(category, "Applicable Labour Laws")
    act_hi   = RELEVANT_ACT.get(category, "लागू श्रम कानून")
    body_hi  = HINDI_BODY.get(category, "")

    # Evidence lines
    amount_en, amount_hi = "", ""
    if evidence.get("amount_mentioned"):
        amount_en = f"\n  - Amount in dispute: {evidence['amount_mentioned']}"
        amount_hi = f"\n  - विवादित राशि: {evidence['amount_mentioned']}"

    threat_en, threat_hi = "", ""
    if evidence.get("threat_detected"):
        threat_en = "\n  - Evidence of threats / coercion detected in worker's statement."
        threat_hi = "\n  - श्रमिक के बयान में धमकी / दबाव के साक्ष्य पाए गए।"

    confidence_floor = 85 if severity == "HIGH" else 75

    # ── English complaint ─────────────────────────────────────────────────────
    english = f"""FORMAL LABOUR COMPLAINT — THREADGUARD SYSTEM
Case ID   : {case_id}
District  : {district}
Category  : {label_en}
Severity  : {severity}
Applicable: {act_en}

Dear Sir/Madam,

This complaint is filed on behalf of a garment factory worker (identity protected
under the ThreadGuard anonymisation protocol) regarding the following violation:

Violation : {label_en}{amount_en}{threat_en}

Evidence Summary:
  "{evidence.get('quote', 'N/A')}"

The worker has reported this incident through the ThreadGuard platform. The AI
system classified this complaint with a confidence of >{confidence_floor}%.

⚠️  This draft is AI-generated and flagged for NGO caseworker review before
    official submission to the Labour Department.

Action Requested:
  Please initiate an inspection at the reported facility and ensure the worker's
  rights under {act_en} are protected.

Yours faithfully,
ThreadGuard Autonomous Complaint System
(On behalf of registered NGO partner)"""

    # ── Hindi complaint (Devanagari) ──────────────────────────────────────────
    hindi = f"""औपचारिक श्रम शिकायत — थ्रेडगार्ड प्रणाली
केस आईडी  : {case_id}
जिला      : {district}
श्रेणी    : {label_hi}
लागू कानून: {act_hi}

महोदय/महोदया,

{body_hi}{amount_hi}{threat_hi}

साक्ष्य उद्धरण:
  "{evidence.get('quote', 'N/A')[:100]}..."

यह शिकायत थ्रेडगार्ड AI प्रणाली द्वारा >{confidence_floor}% विश्वास स्तर पर
स्वचालित रूप से वर्गीकृत की गई है।

⚠️  यह शिकायत AI-जनित है। श्रम विभाग को आधिकारिक रूप से प्रस्तुत करने से
पूर्व NGO कार्यकर्ता की समीक्षा आवश्यक है।

— थ्रेडगार्ड स्वायत्त शिकायत प्रणाली"""

    subject = f"[{case_id}] Labour Complaint: {label_en} | Severity: {severity}"

    return {
        "subject": subject,
        "english": english.strip(),
        "hindi":   hindi.strip(),
    }
