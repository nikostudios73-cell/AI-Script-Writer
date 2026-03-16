"""
Audio transcription using faster-whisper.
Converts downloaded Instagram video audio into a text transcript.
"""

import os


def transcribe_audio(audio_path: str, model_size: str = "base") -> str:
    """
    Transcribe an audio file using faster-whisper.

    Args:
        audio_path: Path to the audio file (mp3, m4a, wav, etc.)
        model_size: Whisper model size — tiny | base | small | medium | large-v2 | large-v3
                    Larger models are more accurate but slower.

    Returns:
        Full transcript as a single string.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise ImportError(
            "faster-whisper is not installed. Run: pip install faster-whisper\n"
            "You also need ffmpeg installed on your system."
        )

    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    # Load model — downloads on first use (~150 MB for 'base')
    model = WhisperModel(model_size, device="cpu", compute_type="int8")

    segments, _info = model.transcribe(audio_path, beam_size=5)

    transcript = " ".join(segment.text.strip() for segment in segments)
    return transcript.strip()
