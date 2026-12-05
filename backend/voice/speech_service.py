import asyncio
import os
import tempfile
from pathlib import Path
from typing import Callable, Protocol

from dotenv import load_dotenv

from backend.voice.schemas import Language


class SpeechSynthesisError(RuntimeError):
    """Raised when local text-to-speech cannot produce an audio response."""


class _SpeechEngine(Protocol):
    def getProperty(self, name: str) -> object: ...

    def setProperty(self, name: str, value: object) -> None: ...

    def save_to_file(self, text: str, filename: str) -> None: ...

    def runAndWait(self) -> None: ...

    def stop(self) -> None: ...


SpeechEngineFactory = Callable[[], _SpeechEngine]


class LocalSpeechSynthesisService:
    """Generate WAV speech with the operating system's local speech engine."""

    def __init__(
        self,
        *,
        voice_id: str | None = None,
        engine_factory: SpeechEngineFactory | None = None,
    ) -> None:
        self._voice_id = voice_id
        self._engine_factory = engine_factory

    @classmethod
    def from_environment(cls) -> "LocalSpeechSynthesisService":
        load_dotenv()
        return cls(voice_id=os.getenv("VOICE_TTS_VOICE_ID") or None)

    async def synthesize(self, text: str, language: Language) -> bytes:
        return await asyncio.to_thread(self._synthesize_sync, text, language)

    def _create_engine(self) -> _SpeechEngine:
        if self._engine_factory is not None:
            return self._engine_factory()
        try:
            import pyttsx3
        except ImportError as error:
            raise SpeechSynthesisError(
                "pyttsx3 is not installed. Install the backend requirements "
                "to enable local speech output."
            ) from error
        try:
            return pyttsx3.init()
        except (OSError, RuntimeError) as error:
            raise SpeechSynthesisError(
                "The operating system's local speech engine is unavailable."
            ) from error

    @staticmethod
    def _language_prefixes(language: Language) -> tuple[str, ...]:
        if language == Language.FRENCH:
            return ("fr",)
        if language == Language.ENGLISH:
            return ("en",)
        if language == Language.TUNISIAN_ARABIC:
            return ("ar",)
        if language == Language.MIXED:
            return ("fr", "ar", "en")
        return ()

    @staticmethod
    def _language_name(language: Language) -> str:
        return {
            Language.FRENCH: "French",
            Language.ENGLISH: "English",
            Language.TUNISIAN_ARABIC: "Arabic",
            Language.MIXED: "French, Arabic, or English",
        }.get(language, "requested")

    def _select_voice(self, engine: _SpeechEngine, language: Language) -> None:
        voices = engine.getProperty("voices")
        if not isinstance(voices, list):
            voices = []
        if self._voice_id:
            for voice in voices:
                if getattr(voice, "id", None) == self._voice_id:
                    engine.setProperty("voice", self._voice_id)
                    return
            raise SpeechSynthesisError(
                "VOICE_TTS_VOICE_ID does not match an installed local voice."
            )

        prefixes = self._language_prefixes(language)
        if not prefixes:
            return
        for voice in voices:
            voice_id = getattr(voice, "id", None)
            if not isinstance(voice_id, str):
                continue
            voice_languages = getattr(voice, "languages", [])
            normalized_languages = []
            for locale in voice_languages:
                if isinstance(locale, bytes):
                    normalized_languages.append(
                        "".join(
                            character
                            for character in locale.decode(
                                "ascii", errors="ignore"
                            )
                            if character.isprintable()
                        )
                        .replace("_", "-")
                        .casefold()
                    )
            if any(
                locale.startswith(prefix) or f"-{prefix}" in locale
                for locale in normalized_languages
                for prefix in prefixes
            ):
                engine.setProperty("voice", voice_id)
                return
        raise SpeechSynthesisError(
            f"No installed local voice matches {self._language_name(language)}. "
            "Install a matching operating-system speech voice or configure "
            "VOICE_TTS_VOICE_ID."
        )

    def _synthesize_sync(self, text: str, language: Language) -> bytes:
        engine = self._create_engine()
        output_path: Path | None = None
        try:
            self._select_voice(engine, language)
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as output:
                output_path = Path(output.name)
            engine.save_to_file(text, str(output_path))
            engine.runAndWait()
            audio = output_path.read_bytes()
            if not audio:
                raise SpeechSynthesisError(
                    "The local speech engine returned an empty audio file."
                )
            return audio
        except SpeechSynthesisError:
            raise
        except (OSError, RuntimeError, ValueError) as error:
            raise SpeechSynthesisError(
                "The local speech engine failed to synthesize the response."
            ) from error
        finally:
            try:
                engine.stop()
            finally:
                if output_path is not None and output_path.exists():
                    output_path.unlink()
