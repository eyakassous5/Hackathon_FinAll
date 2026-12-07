import asyncio
import os
from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Callable, Iterable, Protocol

from dotenv import load_dotenv

from backend.voice.schemas import TranscriptionResult


class TranscriptionError(RuntimeError):
    """Raised when a local Whisper model cannot transcribe the audio."""


class TranscriptionConfigurationError(TranscriptionError):
    """Raised when the local Whisper model is not configured."""


class TranscriptionModelUnavailable(TranscriptionError):
    """Raised when a local Whisper dependency or model is unavailable."""


class EmptyTranscriptionError(TranscriptionError):
    """Raised when no speech can be recognized in the audio."""


class _WhisperSegment(Protocol):
    text: str


class _WhisperInfo(Protocol):
    language: str
    language_probability: float


class _WhisperModel(Protocol):
    def transcribe(
        self,
        audio: str,
        *,
        beam_size: int,
        vad_filter: bool,
        language: str | None,
    ) -> tuple[Iterable[_WhisperSegment], _WhisperInfo]: ...


WhisperModelFactory = Callable[..., _WhisperModel]


class FasterWhisperTranscriptionService:
    """Run a local faster-whisper model without downloading model files."""

    def __init__(
        self,
        *,
        model_path: str | Path,
        device: str = "cpu",
        compute_type: str = "int8",
        cpu_threads: int = 4,
        model_factory: WhisperModelFactory | None = None,
    ) -> None:
        self._model_path = Path(model_path).expanduser()
        if not self._model_path.exists():
            raise TranscriptionModelUnavailable(
                "The configured local Whisper model directory was not found. "
                "Download a faster-whisper model and set WHISPER_MODEL_PATH."
            )
        if cpu_threads < 1:
            raise TranscriptionConfigurationError(
                "WHISPER_CPU_THREADS must be a positive integer."
            )
        self._device = device
        self._compute_type = compute_type
        self._cpu_threads = cpu_threads
        self._model_factory = model_factory
        self._model: _WhisperModel | None = None
        self._lock = Lock()

    @classmethod
    def from_environment(
        cls, *, language: str | None = None
    ) -> "FasterWhisperTranscriptionService":
        load_dotenv()
        model_path = os.getenv("WHISPER_MODEL_PATH")
        if language == "ar":
            tunisian_model = os.getenv("WHISPER_TUNISIAN_MODEL", "tiny").strip().lower()
            if tunisian_model not in {"tiny", "small"}:
                raise TranscriptionConfigurationError(
                    "WHISPER_TUNISIAN_MODEL must be tiny or small."
                )
            if tunisian_model == "small":
                model_path = "models/faster-whisper-small"
        if not model_path:
            raise TranscriptionConfigurationError(
                "Set WHISPER_MODEL_PATH to a local faster-whisper model directory."
            )
        try:
            cpu_threads = int(
                os.getenv("WHISPER_CPU_THREADS", str(min(4, os.cpu_count() or 1)))
            )
        except ValueError as error:
            raise TranscriptionConfigurationError(
                "WHISPER_CPU_THREADS must be an integer."
            ) from error
        path = Path(model_path).expanduser()
        if not path.is_absolute():
            path = Path(__file__).resolve().parents[2] / path
        return cls(
            model_path=path,
            device=os.getenv("WHISPER_DEVICE", "cpu"),
            compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8"),
            cpu_threads=cpu_threads,
        )

    async def transcribe(
        self,
        audio_path: str | Path,
        *,
        language: str | None = None,
    ) -> TranscriptionResult:
        return await asyncio.to_thread(
            self._transcribe_sync,
            str(audio_path),
            language,
        )

    def _load_model(self) -> _WhisperModel:
        if self._model_factory is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as error:
                raise TranscriptionModelUnavailable(
                    "faster-whisper is not installed. Install the backend "
                    "requirements before using voice input."
                ) from error
            factory: WhisperModelFactory = WhisperModel
        else:
            factory = self._model_factory

        try:
            self._model = factory(
                str(self._model_path),
                device=self._device,
                compute_type=self._compute_type,
                cpu_threads=self._cpu_threads,
                local_files_only=True,
            )
        except (OSError, RuntimeError, ValueError) as error:
            raise TranscriptionModelUnavailable(
                "The local Whisper model could not be loaded. Verify that "
                "WHISPER_MODEL_PATH points to a valid downloaded model."
            ) from error
        return self._model

    def _transcribe_sync(
        self,
        audio_path: str,
        language: str | None,
    ) -> TranscriptionResult:
        with self._lock:
            started = perf_counter() if language == "ar" else None
            model = self._model or self._load_model()
            try:
                segments, info = model.transcribe(
                    audio_path,
                    beam_size=5,
                    vad_filter=True,
                    language=language,
                )
                text = " ".join(segment.text.strip() for segment in segments).strip()
                if not text:
                    raise EmptyTranscriptionError(
                        "No speech was recognized. Try recording again in a quiet place."
                    )
                return TranscriptionResult(
                    text=text,
                    language=info.language,
                    language_probability=info.language_probability,
                    model_name=self._model_path.name if started is not None else None,
                    processing_seconds=round(perf_counter() - started, 3)
                    if started is not None else None,
                )
            except EmptyTranscriptionError:
                raise
            except (OSError, RuntimeError, ValueError) as error:
                raise TranscriptionError(
                    "The audio could not be decoded or transcribed. Use a supported "
                    "audio format and record the speech again."
                ) from error
            finally:
                # Release Whisper before the subsequent Ollama call on low-RAM PCs.
                self._model = None
