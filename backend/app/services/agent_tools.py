from typing import Dict, Any, List
import logging
import json
import os
import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

# Mock email log — written to disk so the Gradio dashboard can display it
MOCK_EMAIL_LOG_PATH = Path(__file__).parent.parent.parent.parent / "data" / "mock_email_log.jsonl"

# ─── Routing Rules ────────────────────────────────────────────────────────────
# Decision logic from spec:
#   confidence > 0.90 AND HIGH severity → Labour Dept + NGO immediately
#   confidence > 0.75 AND MEDIUM severity → NGO only, flag for review
#   confidence < 0.75 → Do NOT file, ask to clarify

ROUTES = {
    "LABOUR_DEPT": {
        "name": "Labour Department",
        "contact": "labour-dept@mock.threadguard.in",
        "description": "State Labour Department enforcement authority",
    },
    "NGO": {
        "name": "Garment Labour Union (NGO)",
        "contact": "cases@mock.glu-ngo.in",
        "description": "Partner NGO for case review and worker support",
    },
}


def route_complaint(severity: str, confidence: float) -> List[str]:
    """
    Decides routing based on severity and confidence.
    Thresholds are aligned with the classifier's env-configurable values.
    - confidence ≥ 0.82 AND HIGH severity → Labour Dept + NGO
    - confidence ≥ 0.65              → NGO only
    - confidence <  0.65              → Do not file
    """
    if confidence >= 0.82 and severity == "HIGH":
        return ["LABOUR_DEPT", "NGO"]
    elif confidence >= 0.65:
        return ["NGO"]
    else:
        return []  # Do not file


def send_alert(
    routes: List[str],
    complaint: Dict[str, str],
    case_record: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Mock alert sender — logs to data/mock_email_log.jsonl.
    In production this would fire real emails/webhooks via SendGrid / Mailgun.
    The log file is read by the Gradio dashboard “Alert Log” tab.
    """
    receipts = []
    for route_key in routes:
        route = ROUTES.get(route_key)
        if not route:
            continue

        receipt = {
            "timestamp":         datetime.datetime.utcnow().isoformat() + "Z",
            "case_id":           case_record["case_id"],
            "route":             route_key,
            "recipient_name":    route["name"],
            "recipient_contact": route["contact"],
            "subject":           complaint["subject"],
            "status":            "SENT_MOCK",
            "note":              "Demo mode — real delivery disabled. Production: SendGrid/Mailgun.",
        }

        # Append to persistent JSONL log
        try:
            MOCK_EMAIL_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(MOCK_EMAIL_LOG_PATH, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(receipt, ensure_ascii=False) + "\n")
        except Exception as log_err:
            logger.warning(f"[AlertLog] Could not write to log: {log_err}")

        logger.info(
            f"[ALERT] {case_record['case_id']} → {route['name']} <{route['contact']}>"
        )
        receipts.append(receipt)

    return receipts
