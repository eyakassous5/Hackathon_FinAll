import unittest
from decimal import Decimal
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import app
from backend.voice.conversation import ConversationService
from backend.voice.extraction import FinancialExtractionService
from backend.voice.llm_provider import LLMProviderTimeout, LLMProviderUnavailable
from backend.voice.router import _conversation_locks, _conversation_states
from backend.voice.schemas import (
    Intent,
    Language,
    ModelExtraction,
    TranscriptionResult,
    TransactionDraft,
)
from backend.voice.speech_service import SpeechSynthesisError
from backend.voice.transcription_service import TranscriptionConfigurationError


class QueueProvider:
    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.system_prompts: list[str] = []
        self.user_prompts: list[str] = []

    async def generate_structured(
        self, *, system_prompt: str, user_prompt: str
    ) -> str:
        self.system_prompts.append(system_prompt)
        self.user_prompts.append(user_prompt)
        return self.responses.pop(0)


class FakeTranscriptionService:
    def __init__(self, result: TranscriptionResult) -> None:
        self.result = result
        self.audio_contents: bytes | None = None

    async def transcribe(self, audio_path) -> TranscriptionResult:
        self.audio_contents = audio_path.read_bytes()
        return self.result


def extraction_json(
    intent: Intent,
    *,
    assistant_message: str,
    transactions: list[TransactionDraft] | None = None,
) -> str:
    return ModelExtraction(
        intent=intent,
        language=Language.FRENCH,
        assistant_message=assistant_message,
        transactions=transactions or [],
    ).model_dump_json()


class VoiceChatRouteTests(unittest.TestCase):
    def setUp(self) -> None:
        _conversation_states.clear()
        _conversation_locks.clear()

    def test_chat_route_is_in_openapi_and_test_route_remains(self) -> None:
        paths = app.openapi()["paths"]

        self.assertIn("/voice/chat", paths)
        self.assertIn("post", paths["/voice/chat"])
        self.assertIn("/voice/audio", paths)
        self.assertIn("post", paths["/voice/audio"])
        self.assertIn("/voice/speech", paths)
        self.assertIn("post", paths["/voice/speech"])
        self.assertIn("/voice/test", paths)
        with TestClient(app) as client:
            self.assertEqual(client.get("/docs").status_code, 200)

    def test_empty_text_and_arbitrary_user_id_are_rejected(self) -> None:
        with TestClient(app) as client:
            empty_response = client.post(
                "/voice/chat", json={"message": "   "}
            )
            extra_field_response = client.post(
                "/voice/chat",
                json={"message": "Bonjour", "user_id": "untrusted"},
            )

        self.assertEqual(empty_response.status_code, 422)
        self.assertEqual(extra_field_response.status_code, 422)

    def test_chat_uses_service_and_retains_server_side_state(self) -> None:
        provider = QueueProvider(
            [
                extraction_json(
                    Intent.CREATE_EXPENSE,
                    assistant_message="Tu confirmes cette dépense ?",
                    transactions=[
                        TransactionDraft(
                            transaction_type="expense",
                            amount_tnd=Decimal("80"),
                            category_name="materials",
                        )
                    ],
                ),
                extraction_json(
                    Intent.CONFIRM_TRANSACTION,
                    assistant_message="Dépense confirmée, mais pas enregistrée.",
                ),
            ]
        )
        service = ConversationService(FinancialExtractionService(provider))

        with patch(
            "backend.voice.router._create_conversation_service",
            return_value=service,
        ):
            with TestClient(app) as client:
                first = client.post(
                    "/voice/chat",
                    json={"message": "J'ai dépensé 80 DT pour du bois."},
                )
                conversation_id = first.json()["state"]["conversation_id"]
                second = client.post(
                    "/voice/chat",
                    json={
                        "message": "Oui, je confirme.",
                        "conversation_id": conversation_id,
                    },
                )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(
            first.json()["state"]["pending_transactions"][0]["amount_tnd"],
            "80",
        )
        self.assertEqual(second.status_code, 200)
        self.assertTrue(second.json()["ready_to_persist"])
        self.assertEqual(second.json()["persistence_status"], "not_attempted")
        self.assertIn("pending_transactions", provider.user_prompts[1])

    def test_provider_errors_map_to_http_statuses(self) -> None:
        failures = (
            (LLMProviderUnavailable("offline"), 503),
            (LLMProviderTimeout("timed out"), 504),
        )
        for error, expected_status in failures:
            with self.subTest(expected_status=expected_status):
                with patch(
                    "backend.voice.router._create_conversation_service",
                    side_effect=error,
                ):
                    with TestClient(app) as client:
                        response = client.post(
                            "/voice/chat",
                            json={"message": "J'ai dépensé 80 DT pour du bois."},
                        )

                self.assertEqual(response.status_code, expected_status)

    def test_invalid_model_json_maps_to_bad_gateway(self) -> None:
        provider = QueueProvider(["not valid JSON"])
        service = ConversationService(FinancialExtractionService(provider))
        with patch(
            "backend.voice.router._create_conversation_service",
            return_value=service,
        ):
            with TestClient(app) as client:
                response = client.post(
                    "/voice/chat",
                    json={"message": "J'ai dépensé 80 DT pour du bois."},
                )

        self.assertEqual(response.status_code, 502)
        self.assertIn("detail", response.json())

    def test_audio_route_transcribes_then_uses_existing_chat_service(self) -> None:
        transcription_service = FakeTranscriptionService(
            TranscriptionResult(
                text="J'ai dépensé 80 DT pour acheter du bois.",
                language="fr",
                language_probability=0.95,
            )
        )
        provider = QueueProvider(
            [
                extraction_json(
                    Intent.CREATE_EXPENSE,
                    assistant_message="Dépense de 80 TND pour du bois. Confirmez-vous ?",
                    transactions=[
                        TransactionDraft(
                            transaction_type="expense",
                            amount_tnd=Decimal("80"),
                            category_name="materials",
                        )
                    ],
                )
            ]
        )
        conversation_service = ConversationService(
            FinancialExtractionService(provider)
        )

        with patch(
            "backend.voice.router._create_transcription_service",
            return_value=transcription_service,
        ), patch(
            "backend.voice.router._create_conversation_service",
            return_value=conversation_service,
        ):
            with TestClient(app) as client:
                response = client.post(
                    "/voice/audio",
                    files={"audio": ("recording.wav", b"sample audio", "audio/wav")},
                )

        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(transcription_service.audio_contents, b"sample audio")
        self.assertEqual(
            payload["transcription"]["text"],
            "J'ai dépensé 80 DT pour acheter du bois.",
        )
        self.assertEqual(payload["conversation"]["intent"], "CREATE_EXPENSE")
        self.assertEqual(
            payload["conversation"]["state"]["pending_transactions"][0]["amount_tnd"],
            "80",
        )
        self.assertEqual(
            payload["conversation"]["persistence_status"],
            "not_attempted",
        )

    def test_audio_route_rejects_empty_audio_and_reports_missing_model(self) -> None:
        with TestClient(app) as client:
            empty = client.post(
                "/voice/audio",
                files={"audio": ("recording.wav", b"", "audio/wav")},
            )
        self.assertEqual(empty.status_code, 422)

        with patch(
            "backend.voice.router._create_transcription_service",
            side_effect=TranscriptionConfigurationError(
                "Set WHISPER_MODEL_PATH."
            ),
        ):
            with TestClient(app) as client:
                missing_model = client.post(
                    "/voice/audio",
                    files={"audio": ("recording.wav", b"audio", "audio/wav")},
                )
        self.assertEqual(missing_model.status_code, 503)

    def test_spoken_cancellation_clears_the_audio_conversation_draft(self) -> None:
        class QueueTranscriptionService:
            def __init__(self) -> None:
                self.results = [
                    TranscriptionResult(
                        text="J'ai dépensé 80 DT pour du bois.",
                        language="fr",
                    ),
                    TranscriptionResult(
                        text="Non, annule cette opération.",
                        language="fr",
                    ),
                ]

            async def transcribe(self, audio_path) -> TranscriptionResult:
                audio_path.read_bytes()
                return self.results.pop(0)

        transcription_service = QueueTranscriptionService()
        provider = QueueProvider(
            [
                extraction_json(
                    Intent.CREATE_EXPENSE,
                    assistant_message="Dépense de 80 TND. Confirmez-vous ?",
                    transactions=[
                        TransactionDraft(
                            transaction_type="expense",
                            amount_tnd=Decimal("80"),
                            category_name="materials",
                        )
                    ],
                ),
                extraction_json(
                    Intent.CANCEL_TRANSACTION,
                    assistant_message="D'accord, j'annule cette opération.",
                ),
            ]
        )
        conversation_service = ConversationService(
            FinancialExtractionService(provider)
        )

        with patch(
            "backend.voice.router._create_transcription_service",
            return_value=transcription_service,
        ), patch(
            "backend.voice.router._create_conversation_service",
            return_value=conversation_service,
        ):
            with TestClient(app) as client:
                proposed = client.post(
                    "/voice/audio",
                    files={"audio": ("first.wav", b"first", "audio/wav")},
                )
                conversation_id = proposed.json()["conversation"]["state"][
                    "conversation_id"
                ]
                cancelled = client.post(
                    "/voice/audio",
                    data={"conversation_id": conversation_id},
                    files={"audio": ("second.wav", b"second", "audio/wav")},
                )

        self.assertEqual(proposed.status_code, 200, proposed.text)
        self.assertEqual(cancelled.status_code, 200, cancelled.text)
        cancelled_conversation = cancelled.json()["conversation"]
        self.assertEqual(cancelled_conversation["intent"], "CANCEL_TRANSACTION")
        self.assertEqual(
            cancelled_conversation["state"]["pending_transactions"],
            [],
        )
        self.assertEqual(cancelled_conversation["persistence_status"], "not_attempted")

    def test_speech_route_returns_local_wav_audio(self) -> None:
        class FakeSpeechService:
            def __init__(self) -> None:
                self.text = ""
                self.language = Language.UNKNOWN

            async def synthesize(self, text: str, language: Language) -> bytes:
                self.text = text
                self.language = language
                return b"RIFF-local-audio"

        speech_service = FakeSpeechService()
        with patch(
            "backend.voice.router._create_speech_service",
            return_value=speech_service,
        ):
            with TestClient(app) as client:
                response = client.post(
                    "/voice/speech",
                    json={"text": "Bonjour.", "language": "FRENCH"},
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "audio/wav")
        self.assertEqual(response.content, b"RIFF-local-audio")
        self.assertEqual(speech_service.text, "Bonjour.")
        self.assertEqual(speech_service.language, Language.FRENCH)

    def test_speech_route_reports_local_engine_failure(self) -> None:
        class UnavailableSpeechService:
            async def synthesize(
                self, _text: str, _language: Language
            ) -> bytes:
                raise SpeechSynthesisError("Local voice unavailable.")

        with patch(
            "backend.voice.router._create_speech_service",
            return_value=UnavailableSpeechService(),
        ):
            with TestClient(app) as client:
                response = client.post(
                    "/voice/speech",
                    json={"text": "Bonjour.", "language": "FRENCH"},
                )

        self.assertEqual(response.status_code, 503)
        self.assertIn("detail", response.json())


if __name__ == "__main__":
    unittest.main()
