import os
import io
import tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import Dict
from app.services.whisper_service import transcribe_audio
from app.utils.audio_converter import convert_to_wav

router = APIRouter()

# ── Guards ────────────────────────────────────────────────────────────────────
MAX_FILE_BYTES   = 10 * 1024 * 1024   # 10 MB
MAX_DURATION_SEC = 120                  # 2 minutes


def _check_upload_size(data: bytes, filename: str) -> None:
    """Raise HTTP 413 if the payload exceeds MAX_FILE_BYTES."""
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Audio file too large ({len(data) // (1024*1024)} MB). "
                f"Maximum allowed size is {MAX_FILE_BYTES // (1024*1024)} MB. "
                "Please trim the recording and try again."
            ),
        )


def _check_audio_duration(wav_path: str) -> None:
    """
    Raise HTTP 413 if audio is longer than MAX_DURATION_SEC.
    Uses pydub (already a dependency) to read duration without Whisper.
    """
    try:
        from pydub import AudioSegment
        AudioSegment.converter = r"C:\Users\arpit\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin\ffmpeg.exe"
        AudioSegment.ffprobe   = r"C:\Users\arpit\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin\ffprobe.exe"
        audio = AudioSegment.from_file(wav_path)
        duration_sec = len(audio) / 1000.0
        if duration_sec > MAX_DURATION_SEC:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"Audio too long ({duration_sec:.0f} s). "
                    f"Maximum allowed duration is {MAX_DURATION_SEC} seconds. "
                    "Please record a shorter clip."
                ),
            )
    except HTTPException:
        raise
    except Exception:
        # If pydub can't read it, let Whisper surface the error naturally
        pass


@router.post("/transcribe")
async def transcribe_endpoint(file: UploadFile = File(...)) -> Dict:
    """
    Accepts an audio file and returns the transcribed text.
    Guards:
      - File size ≤ 10 MB  (returns 413 with clear message)
      - Duration   ≤ 120 s (returns 413 with clear message)
    Handles format conversion and multi-language transcription.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")

    data = await file.read()

    # Guard 1: file size
    _check_upload_size(data, file.filename)

    # Write to a named temp file so convert_to_wav can access it
    suffix = os.path.splitext(file.filename)[1] or ".audio"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(data)
        temp_path = tmp.name

    wav_path = None
    try:
        # Convert to WAV if needed
        wav_path = convert_to_wav(temp_path)

        # Guard 2: duration
        _check_audio_duration(wav_path)

        # Transcribe using Whisper
        result = transcribe_audio(wav_path)
        return result

    finally:
        # Always clean up — privacy guarantee
        for p in [temp_path, wav_path]:
            if p and os.path.exists(p) and p != temp_path or p == temp_path:
                try:
                    os.remove(p)
                except OSError:
                    pass
