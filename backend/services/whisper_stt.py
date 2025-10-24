"""
Speech-to-Text service using OpenAI Whisper API
Much more accurate than Vosk for natural speech recognition
"""
import os
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

class WhisperSTTService:
    """
    Speech-to-Text service using OpenAI Whisper API
    """

    def __init__(self):
        """Initialize Whisper STT service"""
        if not OPENAI_API_KEY:
            print("[Whisper] Warning: OPENAI_API_KEY not set - Whisper STT unavailable")
            self.client = None
        else:
            self.client = AsyncOpenAI(api_key=OPENAI_API_KEY)

    async def transcribe(self, audio_file) -> str:
        """
        Transcribe audio to text using Whisper API

        Args:
            audio_file: Audio file object (FastAPI UploadFile)

        Returns:
            Transcribed text
        """
        if not self.client:
            raise ValueError("OPENAI_API_KEY not set - Whisper STT unavailable")

        try:
            # Whisper API expects a file-like object with filename
            # Pass as tuple: (filename, file_content, content_type)
            transcript = await self.client.audio.transcriptions.create(
                model="whisper-1",
                file=(audio_file.filename, audio_file.file, audio_file.content_type),
                response_format="text"
            )

            return transcript.strip()
        except Exception as e:
            print(f"[Whisper] Transcription error: {str(e)}")
            raise


# Create singleton instance
whisper_stt_service = WhisperSTTService()
