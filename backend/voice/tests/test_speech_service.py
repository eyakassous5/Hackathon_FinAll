import unittest
from pathlib import Path
from types import SimpleNamespace

from backend.voice.schemas import Language
from backend.voice.speech_service import (
    LocalSpeechSynthesisService,
    SpeechSynthesisError,
)


class FakeSpeechEngine:
    def __init__(self) -> None:
        self.selected_voice = None
        self.stopped = False

    def getProperty(self, name: str) -> object:
        if name == "voices":
            return [
                SimpleNamespace(
                    id="fr-local",
                    languages=[b"\x05fr-FR"],
                )
            ]
        raise AssertionError(f"Unexpected engine property: {name}")

    def setProperty(self, name: str, value: object) -> None:
        if name == "voice":
            self.selected_voice = value

    def save_to_file(self, text: str, filename: str) -> None:
        Path(filename).write_bytes(b"RIFF-local-audio")

    def runAndWait(self) -> None:
        return None

    def stop(self) -> None:
        self.stopped = True


class SpeechServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_synthesizes_locally_and_selects_matching_voice(self) -> None:
        engine = FakeSpeechEngine()
        service = LocalSpeechSynthesisService(engine_factory=lambda: engine)

        audio = await service.synthesize("Bonjour.", Language.FRENCH)

        self.assertEqual(audio, b"RIFF-local-audio")
        self.assertEqual(engine.selected_voice, "fr-local")
        self.assertTrue(engine.stopped)

    async def test_missing_language_voice_is_reported_instead_of_using_wrong_voice(
        self,
    ) -> None:
        class NoMatchingVoiceEngine(FakeSpeechEngine):
            def getProperty(self, name: str) -> object:
                if name == "voices":
                    return []
                return super().getProperty(name)

        service = LocalSpeechSynthesisService(
            engine_factory=NoMatchingVoiceEngine
        )

        with self.assertRaisesRegex(SpeechSynthesisError, "No installed local voice"):
            await service.synthesize("Aslema.", Language.TUNISIAN_ARABIC)

    async def test_mixed_arabic_text_rejects_even_a_forced_french_voice(self) -> None:
        engine = FakeSpeechEngine()
        service = LocalSpeechSynthesisService(
            voice_id="fr-local", engine_factory=lambda: engine
        )

        with self.assertRaisesRegex(SpeechSynthesisError, "No installed local voice"):
            await service.synthesize("Bonjour \u0639\u0633\u0644\u0627\u0645\u0629", Language.MIXED)

        self.assertIsNone(engine.selected_voice)
        self.assertTrue(engine.stopped)


if __name__ == "__main__":
    unittest.main()
