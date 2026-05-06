"""
Integration test: full voice → complaint pipeline.

Uses a synthetic WAV generated in-memory (no real audio file needed) and
mocks both Whisper and the BART classifier so the test runs without GPU.
The important thing is that the service boundaries fire correctly end-to-end.
"""
import io
import struct
import wave
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_wav_bytes(duration_sec: float = 1.0, sample_rate: int = 16000) -> bytes:
    """Create a minimal silent WAV file in memory (no ffmpeg needed)."""
    n_samples = int(duration_sec * sample_rate)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack("<" + "h" * n_samples, *([0] * n_samples)))
    return buf.getvalue()


HINDI_TRANSCRIPT = (
    "Mujhe is hafte teen din ke paise nahi mile. "
    "Supervisor ne kaha sign karo warna naukri jaayegi."
)

MOCK_WHISPER_RESULT = {
    "text": HINDI_TRANSCRIPT,
    "language": "hi",
    "model_used": "medium",
}

MOCK_CLASSIFICATION = {
    "violation_detected": True,
    "category": "WAGE_THEFT",
    "confidence": 0.87,
    "severity": "HIGH",
    "evidence": {
        "amount_mentioned": "teen din ke paise",
        "date_mentioned": "is hafte",
        "threat_detected": True,
        "supervisor_mentioned": True,
        "quote": HINDI_TRANSCRIPT[:120],
    },
}


# ── Integration Tests ─────────────────────────────────────────────────────────

@patch("app.routes.agent.transcribe_audio", return_value=MOCK_WHISPER_RESULT)
@patch("app.routes.agent.classify_violation", return_value=MOCK_CLASSIFICATION)
def test_voice_to_complaint_full_pipeline(mock_classify, mock_transcribe):
    """
    End-to-end: audio bytes → /api/agent/process/voice → complaint filed.
    Mocks Whisper + BART so this runs on any machine without GPU.
    """
    wav_data = _make_wav_bytes()
    response = client.post(
        "/api/agent/process/voice",
        files={"file": ("demo_hindi.wav", wav_data, "audio/wav")},
        data={"district": "Bengaluru Urban"},
    )

    assert response.status_code == 200, f"Unexpected status: {response.text}"
    data = response.json()

    # Core assertion: complaint was filed
    assert data["action_taken"] == "COMPLAINT_FILED", f"Expected COMPLAINT_FILED, got: {data}"

    # Case ID present and correctly formatted
    case_id = data.get("case_id", "")
    assert case_id.startswith("TG-"), f"Bad case_id format: {case_id}"
    assert len(case_id) == 11, f"case_id length wrong: {case_id}"  # TG- + 8 hex

    # Routing: HIGH + 0.87 confidence → LABOUR_DEPT + NGO
    assert "LABOUR_DEPT" in data["routes"], f"Missing LABOUR_DEPT in {data['routes']}"
    assert "NGO" in data["routes"], f"Missing NGO in {data['routes']}"

    # Bilingual complaint present
    draft = data.get("complaint_draft", {})
    assert "english" in draft, "Missing English complaint draft"
    assert "hindi" in draft, "Missing Hindi complaint draft"
    # Verify Devanagari is present (औपचारिक)
    assert "औपचारिक" in draft["hindi"], "Hindi complaint not in Devanagari script"

    # Transcript echoed back
    assert "transcript" in data
    assert data["language_detected"] == "hi"


@patch("app.routes.agent.transcribe_audio", return_value=MOCK_WHISPER_RESULT)
@patch("app.routes.agent.classify_violation")
def test_voice_pipeline_low_confidence_no_complaint(mock_classify, mock_transcribe):
    """When classifier returns low confidence, no complaint should be filed."""
    mock_classify.return_value = {
        "violation_detected": False,
        "confidence": 0.52,
        "reason": "Confidence below threshold — ask worker to clarify",
    }
    wav_data = _make_wav_bytes()
    response = client.post(
        "/api/agent/process/voice",
        files={"file": ("test.wav", wav_data, "audio/wav")},
        data={"district": "Chennai"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["action_taken"] == "NO_COMPLAINT_FILED"
    assert data["case_id"] is None


def test_voice_pipeline_file_too_large():
    """Files > 10 MB must be rejected with HTTP 413."""
    big_data = b"0" * (11 * 1024 * 1024)  # 11 MB
    response = client.post(
        "/api/agent/process/voice",
        files={"file": ("big.wav", big_data, "audio/wav")},
        data={"district": "Delhi"},
    )
    assert response.status_code == 413
    assert "too large" in response.json()["detail"].lower()


def test_voice_pipeline_no_file():
    """Missing file should return 422."""
    response = client.post(
        "/api/agent/process/voice",
        data={"district": "Mumbai Suburban"},
    )
    assert response.status_code == 422
