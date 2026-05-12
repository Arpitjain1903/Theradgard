import os
import tempfile
import logging
from pydub import AudioSegment
AudioSegment.converter = r"C:\Users\arpit\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin\ffmpeg.exe"
AudioSegment.ffprobe   = r"C:\Users\arpit\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin\ffprobe.exe"

logger = logging.getLogger(__name__)


def convert_to_wav(input_path: str) -> str:
    """
    Converts various audio formats (mp3, ogg, m4a, webm …) to WAV for Whisper.

    Returns the path to the converted WAV file.
    If the input is already a WAV file, returns the input path unchanged.

    Privacy guarantee:
    - The output WAV is written to a *named* temporary file created with
      tempfile.NamedTemporaryFile(delete=False).
    - The caller is responsible for deleting both input_path AND the returned
      path after use (the route handlers already do this in try/finally blocks).
    - If pydub's export() raises mid-way, the partial temp file is cleaned up
      here in the except/finally clause so nothing lingers in the OS temp dir.
    """
    ext = os.path.splitext(input_path)[1].lower()

    if ext == ".wav":
        return input_path

    # Create a temp file that we control — delete=False so pydub can write to it.
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp_path = tmp.name
    tmp.close()  # close the handle; pydub will open it independently

    try:
        logger.debug(f"[AudioConverter] Converting {input_path!r} → WAV at {tmp_path!r}")
        audio = AudioSegment.from_file(input_path)
        audio.export(tmp_path, format="wav")
        logger.debug("[AudioConverter] Conversion successful.")
        return tmp_path
    except Exception as exc:
        # Partial or empty temp file — remove it so it doesn't linger.
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
                logger.warning(f"[AudioConverter] Cleaned up partial temp file {tmp_path!r} after error.")
        except OSError:
            pass
        logger.error(f"[AudioConverter] Conversion failed for {input_path!r}: {exc}")
        # Re-raise so the caller can decide whether to try the original file.
        raise
