import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from backend.voice.transcription_service import (
    EmptyTranscriptionError,
    FasterWhisperTranscriptionService,
    TranscriptionModelUnavailable,
)


class TranscriptionServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_transcribes_audio_and_returns_detected_language(self) -> None:
        transcribe_options: dict[str, object] = {}

        def transcribe(audio_path: str, **kwargs: object):
            transcribe_options.update(kwargs)
            return (
                [SimpleNamespace(text=" J'ai dépensé 80 dinars. ")],
                SimpleNamespace(language="ar", language_probability=0.97),
            )

        fake_model = SimpleNamespace(
            transcribe=transcribe
        )
        factory_calls: list[dict[str, object]] = []

        def model_factory(
            _model_path: str, **kwargs: object
        ) -> SimpleNamespace:
            factory_calls.append(kwargs)
            return fake_model

        with tempfile.TemporaryDirectory() as directory:
            model_path = Path(directory) / "model"
            model_path.mkdir()
            audio_path = Path(directory) / "sample.wav"
            audio_path.write_bytes(b"audio")
            service = FasterWhisperTranscriptionService(
                model_path=model_path,
                model_factory=model_factory,
            )

            result = await service.transcribe(audio_path, language="ar")

        self.assertEqual(result.text, "J'ai dépensé 80 dinars.")
        self.assertEqual(result.language, "ar")
        self.assertEqual(result.language_probability, 0.97)
        self.assertEqual(factory_calls[0]["local_files_only"], True)
        self.assertEqual(transcribe_options["language"], "ar")
        self.assertEqual(result.model_name, "model")
        self.assertGreaterEqual(result.processing_seconds, 0)

    def test_small_override_only_changes_tunisian_model(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            tiny = Path(directory)
            env = {
                "WHISPER_MODEL_PATH": str(tiny),
                "WHISPER_TUNISIAN_MODEL": "small",
                "WHISPER_DEVICE": "cpu",
                "WHISPER_COMPUTE_TYPE": "int8",
                "WHISPER_CPU_THREADS": "4",
            }
            with patch("backend.voice.transcription_service.load_dotenv"), patch.dict("os.environ", env):
                with patch.object(FasterWhisperTranscriptionService, "__init__", return_value=None) as init:
                    FasterWhisperTranscriptionService.from_environment(language="ar")
                    self.assertEqual(init.call_args.kwargs["model_path"].name, "faster-whisper-small")
                    FasterWhisperTranscriptionService.from_environment(language="fr")
                    init.assert_called_with(model_path=tiny, device="cpu", compute_type="int8", cpu_threads=4)
                with patch.dict("os.environ", {"WHISPER_TUNISIAN_MODEL": "tiny"}):
                    self.assertEqual(
                        FasterWhisperTranscriptionService.from_environment(language="ar")._model_path,
                        tiny,
                    )

    async def test_empty_recognition_is_reported_without_fake_transcript(self) -> None:
        fake_model = SimpleNamespace(
            transcribe=lambda _audio_path, **_kwargs: (
                [],
                SimpleNamespace(language="fr", language_probability=0.2),
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            model_path = Path(directory) / "model"
            model_path.mkdir()
            audio_path = Path(directory) / "silent.wav"
            audio_path.write_bytes(b"audio")
            service = FasterWhisperTranscriptionService(
                model_path=model_path,
                model_factory=lambda *_args, **_kwargs: fake_model,
            )

            with self.assertRaises(EmptyTranscriptionError):
                await service.transcribe(audio_path)

    def test_missing_local_model_is_reported(self) -> None:
        with self.assertRaises(TranscriptionModelUnavailable):
            FasterWhisperTranscriptionService(
                model_path="missing-local-whisper-model"
            )


if __name__ == "__main__":
    unittest.main()
