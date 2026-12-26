import io
import logging

from openai import AsyncOpenAI

from medlart_agent_phase1.config import get_settings

logger = logging.getLogger(__name__)

# Vocabulary hints to improve transcription accuracy for MedlArt context
MEDLART_VOCABULARY = (
    "MedlArt, rhinoplastie, rhinoplasty, liposuccion, liposuction, "
    "augmentation mammaire, breast augmentation, devis, quote, "
    "consultation, coordinateur, coordinator, Tunisie, Tunisia, "
    "EUR, euros, dinars, TND, prix, price."
)


async def transcribe_audio(audio_bytes: bytes, language: str | None = None) -> str:
    """Transcribe audio using gpt-transcribe. Returns text transcript."""
    settings = get_settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    # Create a file-like object for the API
    audio_file = io.BytesIO(audio_bytes)
    audio_file.name = "audio.mp3"  # Filename hint for the API

    try:
        if language:
            transcript = await client.audio.transcriptions.create(
                model="gpt-transcribe",
                file=audio_file,
                language=language,
                prompt=MEDLART_VOCABULARY,
                response_format="text",
            )
        else:
            transcript = await client.audio.transcriptions.create(
                model="gpt-transcribe",
                file=audio_file,
                prompt=MEDLART_VOCABULARY,
                response_format="text",
            )
        return transcript.strip() if transcript else ""
    except Exception as e:
        logger.error(f"Audio transcription failed: {e}")
        raise
