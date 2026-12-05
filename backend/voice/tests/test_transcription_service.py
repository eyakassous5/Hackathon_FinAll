import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from backend.voice.transcription_service import (
    EmptyTranscriptionError,
    FasterWhisperTranscriptionService,
    TranscriptionModelUnavailable,
)


class TranscriptionServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_transcribes_audio_and_returns_detected_language(self) -> None:
        fake_model = SimpleNamespace(
            transcribe=lambda audio_path, **kwargs: (
                [SimpleNamespace(text=" J'ai dépensé 80 dinars. ")],
                SimpleNamespace(language="fr", language_probability=0.97),
            )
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

            result = await service.transcribe(audio_path)

        self.assertEqual(result.text, "J'ai dépensé 80 dinars.")
        self.assertEqual(result.language, "fr")
        self.assertEqual(result.language_probability, 0.97)
        self.assertEqual(factory_calls[0]["local_files_only"], True)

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
