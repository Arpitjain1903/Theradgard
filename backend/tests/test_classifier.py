from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.services.evidence_extractor import extract_evidence
from app.services.classifier_service import classify_violation, _get_severity

client = TestClient(app)

# ─── Evidence Extractor Tests (no model needed) ────────────────────────────────

def test_evidence_extractor_finds_amount():
    text = "Mujhe is hafte 3 din ke paise nahi mile"
    ev = extract_evidence(text, "WAGE_THEFT")
    assert ev["amount_mentioned"] is not None or ev["days_unpaid"] is not None

def test_evidence_extractor_detects_threat():
    text = "supervisor ne kaha sign karo warna naukri jaayegi"
    ev = extract_evidence(text, "WAGE_THEFT")
    assert ev["threat_detected"] is True

def test_evidence_extractor_no_threat():
    text = "mujhe overtime karna pada lekin koi baat nahi"
    ev = extract_evidence(text, "FORCED_OVERTIME")
    assert ev["threat_detected"] is False

def test_evidence_extractor_quote_truncated():
    long_text = "a" * 200
    ev = extract_evidence(long_text, "WAGE_THEFT")
    assert ev["quote"].endswith("...")

# ─── Severity Tests ────────────────────────────────────────────────────────────

def test_severity_high():
    assert _get_severity("WAGE_THEFT", 0.95) == "HIGH"

def test_severity_medium():
    assert _get_severity("WAGE_THEFT", 0.80) == "MEDIUM"

def test_severity_low():
    assert _get_severity("VERBAL_ABUSE", 0.60) == "LOW"

# ─── API endpoint Tests (classifier mocked) ────────────────────────────────────

@patch("app.routes.analyze.classify_violation")
def test_analyze_endpoint_violation_detected(mock_classify):
    mock_classify.return_value = {
        "violation_detected": True,
        "category": "WAGE_THEFT",
        "confidence": 0.94,
        "evidence": {"amount_mentioned": "3 din ke paise", "threat_detected": True, "quote": "..."},
        "severity": "HIGH",
    }
    response = client.post("/api/analyze", json={"transcript": "Mujhe paise nahi mile"})
    assert response.status_code == 200
    data = response.json()
    assert data["violation_detected"] is True
    assert data["category"] == "WAGE_THEFT"
    assert data["severity"] == "HIGH"

@patch("app.routes.analyze.classify_violation")
def test_analyze_endpoint_no_violation(mock_classify):
    mock_classify.return_value = {
        "violation_detected": False,
        "reason": "Confidence below threshold — ask worker to clarify",
    }
    response = client.post("/api/analyze", json={"transcript": "Aaj mausam theek tha"})
    assert response.status_code == 200
    assert response.json()["violation_detected"] is False

def test_analyze_endpoint_empty_transcript():
    response = client.post("/api/analyze", json={"transcript": "   "})
    assert response.status_code == 400

def test_analyze_endpoint_missing_body():
    response = client.post("/api/analyze")
    assert response.status_code == 422
