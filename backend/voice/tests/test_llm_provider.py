import json
import os
import socket
import unittest
from http.client import HTTPResponse
from urllib.error import HTTPError, URLError
from unittest.mock import MagicMock, patch

from backend.voice.llm_provider import (
    LLMProviderConfigurationError,
    LLMProviderError,
    LLMProviderInvalidResponse,
    LLMProviderNotConfigured,
    LLMProviderRateLimited,
    LLMProviderTimeout,
    LLMProviderUnavailable,
    OllamaStructuredProvider,
)
from backend.voice.schemas import Intent, Language, ModelExtraction


def valid_extraction() -> ModelExtraction:
    return ModelExtraction(
        intent=Intent.GREETING,
        language=Language.FRENCH,
        assistant_message="Bonjour, comment puis-je t'aider ?",
    )


def mock_response(body: bytes) -> MagicMock:
    response = MagicMock(spec=HTTPResponse)
    response.__enter__.return_value = response
    response.read.return_value = body
    return response


def ollama_response(content: str) -> bytes:
    return json.dumps(
        {"message": {"role": "assistant", "content": content}}
    ).encode("utf-8")


class OllamaProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_mocked_http_returns_schema_validated_json(self) -> None:
        response = mock_response(ollama_response(valid_extraction().model_dump_json()))
        provider = OllamaStructuredProvider(model="qwen2.5:1.5b")

        with patch(
            "backend.voice.llm_provider.urlopen", return_value=response
        ) as urlopen:
            result = await provider.generate_structured(
                system_prompt="system",
                user_prompt="user",
            )

        request = urlopen.call_args.args[0]
        request_body = json.loads(request.data)
        self.assertEqual(ModelExtraction.model_validate_json(result), valid_extraction())
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
        self.assertEqual(request_body["model"], "qwen2.5:1.5b")
        self.assertEqual(
            request_body["messages"],
            [
                {"role": "system", "content": "system"},
                {"role": "user", "content": "user"},
            ],
        )
        self.assertEqual(
            request_body["format"], ModelExtraction.model_json_schema()
        )
        self.assertFalse(request_body["stream"])
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 120.0)

    async def test_invalid_api_json_and_invalid_model_json_are_rejected(self) -> None:
        responses = (
            b"not-json",
            ollama_response("not-json"),
            ollama_response(json.dumps({"intent": "CREATE_EXPENSE"})),
        )
        for body in responses:
            with self.subTest(body=body):
                provider = OllamaStructuredProvider(model="test-model")
                with patch(
                    "backend.voice.llm_provider.urlopen",
                    return_value=mock_response(body),
                ):
                    with self.assertRaises(LLMProviderInvalidResponse):
                        await provider.generate_structured(
                            system_prompt="system",
                            user_prompt="user",
                        )

    async def test_missing_chat_content_is_rejected(self) -> None:
        provider = OllamaStructuredProvider(model="test-model")
        with patch(
            "backend.voice.llm_provider.urlopen",
            return_value=mock_response(b'{"message": {"content": ""}}'),
        ):
            with self.assertRaises(LLMProviderInvalidResponse):
                await provider.generate_structured(
                    system_prompt="system",
                    user_prompt="user",
                )

    async def test_http_errors_are_mapped_without_exposing_response_body(self) -> None:
        failures = (
            (408, LLMProviderTimeout),
            (429, LLMProviderRateLimited),
            (400, LLMProviderUnavailable),
            (404, LLMProviderUnavailable),
            (503, LLMProviderUnavailable),
            (401, LLMProviderError),
        )
        for status, expected_error in failures:
            with self.subTest(status=status):
                provider = OllamaStructuredProvider(model="test-model")
                http_error = HTTPError(
                    url="http://127.0.0.1:11434/api/chat",
                    code=status,
                    msg="mocked failure",
                    hdrs=None,
                    fp=None,
                )
                with patch(
                    "backend.voice.llm_provider.urlopen",
                    side_effect=http_error,
                ):
                    with self.assertRaises(expected_error):
                        await provider.generate_structured(
                            system_prompt="system",
                            user_prompt="user",
                        )

    async def test_connection_and_timeout_errors_are_explicit(self) -> None:
        failures = (
            (URLError(ConnectionError("refused")), LLMProviderUnavailable),
            (socket.timeout("timed out"), LLMProviderTimeout),
        )
        for failure, expected_error in failures:
            with self.subTest(expected_error=expected_error.__name__):
                provider = OllamaStructuredProvider(model="test-model")
                with patch(
                    "backend.voice.llm_provider.urlopen",
                    side_effect=failure,
                ):
                    with self.assertRaises(expected_error):
                        await provider.generate_structured(
                            system_prompt="system",
                            user_prompt="user",
                        )

    def test_environment_configuration_requires_model_and_valid_timeout(self) -> None:
        with patch("backend.voice.llm_provider.load_dotenv"):
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(LLMProviderNotConfigured):
                    OllamaStructuredProvider.from_environment()

            with patch.dict(
                os.environ,
                {
                    "OLLAMA_MODEL": "test-model",
                    "OLLAMA_TIMEOUT_SECONDS": "not-a-number",
                },
                clear=True,
            ):
                with self.assertRaises(LLMProviderConfigurationError):
                    OllamaStructuredProvider.from_environment()

            with patch.dict(
                os.environ,
                {"OLLAMA_MODEL": "test-model", "OLLAMA_TIMEOUT_SECONDS": "0"},
                clear=True,
            ):
                with self.assertRaises(LLMProviderConfigurationError):
                    OllamaStructuredProvider.from_environment()

    async def test_environment_configuration_works_without_api_credentials(
        self,
    ) -> None:
        with patch("backend.voice.llm_provider.load_dotenv"):
            with patch.dict(
                os.environ,
                {
                    "OLLAMA_MODEL": "test-model",
                    "OLLAMA_BASE_URL": "http://localhost:11434/",
                    "OLLAMA_TIMEOUT_SECONDS": "18",
                },
                clear=True,
            ):
                provider = OllamaStructuredProvider.from_environment()

        response = mock_response(ollama_response(valid_extraction().model_dump_json()))
        with patch(
            "backend.voice.llm_provider.urlopen", return_value=response
        ) as urlopen:
            await provider.generate_structured(
                system_prompt="system",
                user_prompt="user",
            )

        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://localhost:11434/api/chat")
        self.assertEqual(json.loads(request.data)["model"], "test-model")
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 18.0)

    def test_non_local_server_url_is_rejected(self) -> None:
        with self.assertRaises(LLMProviderConfigurationError):
            OllamaStructuredProvider(
                model="test-model",
                base_url="https://example.com",
            )

if __name__ == "__main__":
    unittest.main()
