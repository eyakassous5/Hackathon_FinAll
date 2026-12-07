import asyncio
import locale
import re
import sys
import os
import tempfile
from types import SimpleNamespace
from pathlib import Path
from typing import Callable, Protocol

from dotenv import load_dotenv

from backend.voice.schemas import Language

try:
    from _ctypes import COMError
    from pywintypes import com_error
except ImportError:
    _BACKEND_ERRORS = (OSError, RuntimeError, ValueError)
else:
    _BACKEND_ERRORS = (OSError, RuntimeError, ValueError, COMError, com_error)


_SPEECH_INIT_ERRORS = (ImportError,) + _BACKEND_ERRORS


class SpeechSynthesisError(RuntimeError):
    """Raised when local text-to-speech cannot produce an audio response."""


class _SpeechEngine(Protocol):
    def getProperty(self, name: str) -> object: ...

    def setProperty(self, name: str, value: object) -> None: ...

    def save_to_file(self, text: str, filename: str) -> None: ...

    def runAndWait(self) -> None: ...

    def stop(self) -> None: ...


SpeechEngineFactory = Callable[[], _SpeechEngine]


class _WindowsSpeechEngine:
    """Use synchronous SAPI file output without a playback event loop."""

    def __init__(self) -> None:
        from win32com.client import Dispatch

        self._dispatch = Dispatch
        self._voice = Dispatch("SAPI.SpVoice")
        self._tokens = {token.Id: token for token in self._voice.GetVoices()}

    def getProperty(self, name: str) -> list:
        return [
            SimpleNamespace(id=key, languages=[token.GetAttribute("Language")])
            for key, token in self._tokens.items()
        ]

    def setProperty(self, name: str, value: object) -> None:
        self._voice.Voice = self._tokens[value]

    def save_to_file(self, text: str, filename: str) -> None:
        stream = self._dispatch("SAPI.SpFileStream")
        stream.Open(filename, 3, False)  # SSFMCreateForWrite
        try:
            self._voice.AudioOutputStream = stream
            self._voice.Speak(text, 0)
        finally:
            stream.Close()

    def runAndWait(self) -> None:
        pass

    def stop(self) -> None:
        pass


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
        if sys.platform == "win32":
            try:
                return _WindowsSpeechEngine()
            except _SPEECH_INIT_ERRORS as error:
                raise SpeechSynthesisError("The Windows speech engine is unavailable.") from error
        try:
            import pyttsx3
        except ImportError as error:
            raise SpeechSynthesisError(
                "pyttsx3 is not installed. Install the backend requirements "
                "to enable local speech output."
            ) from error
        try:
            # The default factory caches engines, including their thread-bound COM objects.
            return pyttsx3.Engine()
        except _BACKEND_ERRORS as error:
            raise SpeechSynthesisError(
                "The operating system's local speech engine is unavailable."
            ) from error

    @staticmethod
    def _voice_locales(voice: object) -> list[str]:
        locales = []
        for value in getattr(voice, "languages", ()) or ():
            if isinstance(value, bytes):
                value = value.decode("ascii", errors="ignore")
            if not isinstance(value, str):
                continue
            for tag in "".join(char for char in value if char.isprintable()).split(";"):
                tag = tag.strip()
                if re.fullmatch(r"[0-9a-fA-F]{3,4}", tag):
                    tag = locale.windows_locale.get(int(tag, 16), tag)
                locales.append(tag.replace("_", "-").lower())
        return locales

    def _select_voice(self, engine: _SpeechEngine, language: Language) -> None:
        voices = engine.getProperty("voices")
        voices = voices if isinstance(voices, list) else []
        prefix = {
            Language.TUNISIAN_ARABIC: "ar",
            Language.FRENCH: "fr",
            Language.ENGLISH: "en",
        }.get(language)
        matching = [
            voice for voice in voices
            if isinstance(getattr(voice, "id", None), str)
            and any(tag.split("-")[0] == prefix for tag in self._voice_locales(voice))
        ]
        chosen = next((voice for voice in matching if voice.id == self._voice_id), None)
        if chosen is None and matching:
            chosen = next(
                (voice for voice in matching if "ar-tn" in self._voice_locales(voice)),
                matching[0],
            )
        if chosen is None:
            raise SpeechSynthesisError("No installed local voice matches the requested language.")
        engine.setProperty("voice", chosen.id)

    def _synthesize_sync(self, text: str, language: Language) -> bytes:
        if re.search(r"[\u0600-\u06ff]", text):
            language = Language.TUNISIAN_ARABIC
        elif language == Language.MIXED:
            language = Language.FRENCH
        if sys.platform == "win32" and self._engine_factory is None:
            try:
                import pythoncom
                pythoncom.CoInitialize()
            except _SPEECH_INIT_ERRORS as error:
                raise SpeechSynthesisError("The Windows speech engine is unavailable.") from error
            try:
                return self._render(text, language)
            finally:
                pythoncom.CoUninitialize()
        return self._render(text, language)

    def _render(self, text: str, language: Language) -> bytes:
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
        except _BACKEND_ERRORS as error:
            raise SpeechSynthesisError(
                "The local speech engine failed to synthesize the response."
            ) from error
        finally:
            try:
                engine.stop()
            except _BACKEND_ERRORS:
                pass
            finally:
                if output_path is not None and output_path.exists():
                    output_path.unlink()
