"""
Text-to-Speech service for VoiceRAG
Integrates with ElevenLabs API for natural voice synthesis
"""
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_API_URL = "https://api.elevenlabs.io/v1/text-to-speech"

class TTSService:
    """
    Text-to-Speech service using ElevenLabs
    """

    def __init__(self):
        """Initialize TTS service"""
        self.api_key = ELEVENLABS_API_KEY
        self.api_url = ELEVENLABS_API_URL
        # Default voice ID (Rachel - natural, clear female voice)
        self.voice_id = "21m00Tcm4TlvDq8ikWAM"

    async def generate_speech(self, text: str, voice_id: str = None) -> bytes:
        """
        Generate speech from text using ElevenLabs

        Args:
            text: Text to convert to speech
            voice_id: Optional voice ID (defaults to Rachel)

        Returns:
            Audio bytes (MP3 format)
        """
        if not self.api_key:
            raise ValueError("ELEVENLABS_API_KEY not set - TTS unavailable")

        voice = voice_id or self.voice_id
        url = f"{self.api_url}/{voice}"

        headers = {
            "Accept": "audio/mpeg",
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }

        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75
            }
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=data, headers=headers)
            response.raise_for_status()
            return response.content


# Create singleton instance
tts_service = TTSService()
