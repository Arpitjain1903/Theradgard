from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.services.anonymizer import generate_case_id, strip_pii, build_anonymous_record
from app.services.agent_tools import route_complaint
from app.services.complaint_drafter import draft_complaint
from app.services.agent_service import run_agent

client = TestClient(app)

# ─── Anonymizer Tests ─────────────────────────────────────────────────────────

def test_case_id_format():
    cid = generate_case_id()
    assert cid.startswith("TG-")
    assert len(cid) == 11  # "TG-" + 8 hex chars

def test_case_id_uniqueness():
    ids = {generate_case_id() for _ in range(100)}
    assert len(ids) == 100  # All unique

def test_strip_pii_phone():
    text = "Mera number hai 9876543210, please call me"
    result = strip_pii(text)
    assert "9876543210" not in result
    assert "[PHONE_REDACTED]" in result

def test_strip_pii_email():
    text = "contact me at worker@gmail.com for details"
    result = strip_pii(text)
    assert "worker@gmail.com" not in result
    assert "[EMAIL_REDACTED]" in result

def test_strip_pii_leaves_complaint_text():
    text = "Supervisor ne kaha naukri jaayegi"
    result = strip_pii(text)
    assert result == text  # No PII to strip

def test_anonymous_record_has_no_name():
    record = build_anonymous_record(
        case_id="TG-ABCD",
        violation_type="WAGE_THEFT",
        district="Bengaluru Urban",
        evidence={"threat_detected": True, "amount_mentioned": "3 din ke paise"},
    )
    assert "name" not in str(record).lower() or record.get("worker_name") is None
    assert record["case_id"] == "TG-ABCD"
    assert record["violation_type"] == "WAGE_THEFT"
    assert record["status"] == "PENDING_REVIEW"

# ─── Routing Tests ────────────────────────────────────────────────────────────

def test_route_high_confidence_high_severity():
    routes = route_complaint(severity="HIGH", confidence=0.85)  # above 0.82 threshold
    assert "LABOUR_DEPT" in routes
    assert "NGO" in routes

def test_route_medium_confidence():
    routes = route_complaint(severity="MEDIUM", confidence=0.70)  # above 0.65 threshold
    assert routes == ["NGO"]

def test_route_low_confidence_no_filing():
    routes = route_complaint(severity="HIGH", confidence=0.55)  # below 0.65 threshold
    assert routes == []

# ─── Complaint Drafter Tests ──────────────────────────────────────────────────

def test_draft_complaint_contains_case_id():
    evidence = {"quote": "Mujhe paise nahi mile", "threat_detected": True, "amount_mentioned": None}
    complaint = draft_complaint("TG-TEST", "WAGE_THEFT", evidence, "HIGH", "Bangalore")
    assert "TG-TEST" in complaint["english"]
    assert "TG-TEST" in complaint["hindi"]

def test_draft_complaint_has_subject():
    evidence = {"quote": "test", "threat_detected": False, "amount_mentioned": "₹500"}
    complaint = draft_complaint("TG-TEST", "FORCED_OVERTIME", evidence, "MEDIUM")
    assert complaint["subject"].startswith("[TG-TEST]")

def test_draft_complaint_bilingual():
    evidence = {"quote": "test", "threat_detected": False, "amount_mentioned": None}
    complaint = draft_complaint("TG-TEST", "VERBAL_ABUSE", evidence, "MEDIUM")
    assert "english" in complaint
    assert "hindi" in complaint
    assert len(complaint["english"]) > 100
    assert len(complaint["hindi"]) > 50

# ─── Agent Service Tests ──────────────────────────────────────────────────────

def test_agent_high_confidence_files_complaint():
    classification = {
        "violation_detected": True,
        "category": "WAGE_THEFT",
        "confidence": 0.94,
        "severity": "HIGH",
        "evidence": {"quote": "Mujhe paise nahi mile", "threat_detected": True, "amount_mentioned": "3 din ke paise"},
    }
    result = run_agent("Mujhe paise nahi mile", classification, "Bengaluru Urban")
    assert result["action_taken"] == "COMPLAINT_FILED"
    assert result["case_id"].startswith("TG-")
    assert "LABOUR_DEPT" in result["routes"]
    assert "complaint_draft" in result
    assert "worker_message" in result

def test_agent_low_confidence_no_complaint():
    classification = {
        "violation_detected": False,
        "confidence": 0.55,
        "reason": "Confidence below threshold",
    }
    result = run_agent("Aaj mausam theek tha", classification)
    assert result["action_taken"] == "NO_COMPLAINT_FILED"
    assert result["case_id"] is None

def test_agent_medium_routes_ngo_only():
    classification = {
        "violation_detected": True,
        "category": "VERBAL_ABUSE",
        "confidence": 0.80,
        "severity": "MEDIUM",
        "evidence": {"quote": "Manager ne gaali di", "threat_detected": False, "amount_mentioned": None},
    }
    result = run_agent("Manager ne gaali di", classification, "Chennai")
    assert result["action_taken"] == "COMPLAINT_FILED"
    assert result["routes"] == ["NGO"]
    assert "LABOUR_DEPT" not in result["routes"]

# ─── API Endpoint Tests ───────────────────────────────────────────────────────

@patch("app.routes.agent.classify_violation")
@patch("app.routes.agent.run_agent")
def test_agent_text_endpoint(mock_agent, mock_classify):
    mock_classify.return_value = {
        "violation_detected": True, "category": "WAGE_THEFT",
        "confidence": 0.94, "severity": "HIGH",
        "evidence": {"quote": "test", "threat_detected": True, "amount_mentioned": None},
    }
    mock_agent.return_value = {
        "action_taken": "COMPLAINT_FILED",
        "case_id": "TG-DEMO",
        "routes": ["LABOUR_DEPT", "NGO"],
        "worker_message": "Aapki shikayat darj...",
    }
    response = client.post("/api/agent/process/text", json={
        "text": "Mujhe paise nahi mile",
        "district": "Bengaluru Urban",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["action_taken"] == "COMPLAINT_FILED"
    assert data["case_id"] == "TG-DEMO"

def test_agent_text_endpoint_empty():
    response = client.post("/api/agent/process/text", json={"text": "   "})
    assert response.status_code == 400
