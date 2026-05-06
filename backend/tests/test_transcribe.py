from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "ThreadGuard API"}

# Note: A full test for /api/transcribe would require a mock audio file.
# We'll mock the endpoint response for a simple test.
def test_transcribe_no_file():
    response = client.post("/api/transcribe")
    assert response.status_code == 422 # Unprocessable entity due to missing file

# Assuming a mock implementation for testing the transcription logic without actual Whisper processing 
# can be added here later using unittest.mock.
