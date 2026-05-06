from typing import Dict, Any, Optional
from app.services.anonymizer import generate_case_id, strip_pii, build_anonymous_record
from app.services.complaint_drafter import draft_complaint
from app.services.agent_tools import route_complaint, send_alert


# ─── Agent System Prompt ──────────────────────────────────────────────────────
# Used for documentation and future LLM integration. The deterministic agent
# below implements this logic directly without an LLM call for speed/cost.
AGENT_SYSTEM_PROMPT = """
You are the ThreadGuard Complaint Agent. Your job is:
1. Assess the violation report from the classifier.
2. Decide whether to file a complaint (only if confidence > 75%).
3. Route to the appropriate authority based on severity.
4. Draft a formal complaint in English and Hindi.
5. NEVER store or include any worker PII in the complaint or records.
6. Always flag the complaint as "AI-generated — requires NGO review".

You must NOT file a complaint if confidence < 75%.
"""


def run_agent(
    transcript: str,
    classification: Dict[str, Any],
    district: str = "Unknown District",
) -> Dict[str, Any]:
    """
    Autonomous agent pipeline:
      1. Check confidence gate
      2. Generate case ID
      3. Strip PII from transcript
      4. Route complaint
      5. Draft bilingual complaint
      6. Send alerts (mock)
      7. Return summary to worker
    """
    violation_detected = classification.get("violation_detected", False)
    confidence = classification.get("confidence", 0.0)
    category = classification.get("category")
    severity = classification.get("severity", "LOW")
    evidence = classification.get("evidence", {})

    # ── Gate: no violation or low confidence ──────────────────────────────────
    if not violation_detected or confidence < 0.75:
        return {
            "action_taken": "NO_COMPLAINT_FILED",
            "reason": classification.get(
                "reason",
                "Confidence below threshold. Please describe the incident in more detail."
            ),
            "case_id": None,
        }

    # ── Step 1: Generate case ID ───────────────────────────────────────────────
    case_id = generate_case_id()

    # ── Step 2: Strip PII from transcript ─────────────────────────────────────
    clean_transcript = strip_pii(transcript)

    # ── Step 3: Build minimal anonymous record ─────────────────────────────────
    case_record = build_anonymous_record(
        case_id=case_id,
        violation_type=category,
        district=district,
        evidence=evidence,
    )

    # ── Step 4: Determine routing ──────────────────────────────────────────────
    routes = route_complaint(severity=severity, confidence=confidence)

    if not routes:
        return {
            "action_taken": "NO_COMPLAINT_FILED",
            "reason": "Routing returned empty — confidence or severity insufficient.",
            "case_id": case_id,
        }

    # ── Step 5: Draft complaint ────────────────────────────────────────────────
    complaint = draft_complaint(
        case_id=case_id,
        category=category,
        evidence=evidence,
        severity=severity,
        district=district,
    )

    # ── Step 6: Send alerts (mock) ─────────────────────────────────────────────
    alert_receipts = send_alert(
        routes=routes,
        complaint=complaint,
        case_record=case_record,
    )

    # ── Step 7: Build response ─────────────────────────────────────────────────
    return {
        "action_taken": "COMPLAINT_FILED",
        "case_id": case_id,
        "violation_type": category,
        "severity": severity,
        "routes": routes,
        "alert_receipts": alert_receipts,
        "complaint_draft": complaint,
        "case_record": case_record,
        "worker_message": (
            f"Aapki shikayat darj kar li gayi hai. Aapka Case ID hai: {case_id}. "
            f"Hum aapko jald hi update karenge. / "
            f"Your complaint has been filed. Case ID: {case_id}. "
            f"An NGO caseworker will review and take action."
        ),
    }
