import tempfile
import asyncio
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from backend.voice.conversation import ConversationService
from backend.voice.conversation_store import ConversationStore
from backend.voice.extraction import (
    FinancialExtractionService,
    StructuredExtractionError,
)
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
from backend.voice.speech_service import (
    LocalSpeechSynthesisService,
    SpeechSynthesisError,
)
from backend.voice.reply_language import localize_reply
from backend.voice.schemas import (
    ConversationState,
    ConversationTurnInput,
    ConversationTurnOutput,
    Language,
    SpeechRequest,
    VoiceAudioResponse,
    VoiceChatRequest,
    TranscriptionResult,
)
from backend.voice.transcription_service import (
    EmptyTranscriptionError,
    FasterWhisperTranscriptionService,
    TranscriptionConfigurationError,
    TranscriptionError,
    TranscriptionModelUnavailable,
)

router = APIRouter(
    prefix="/voice",
    tags=["VOICE"],
)

_conversation_store = ConversationStore.from_environment()
_conversation_locks: dict[UUID, asyncio.Lock] = {}
_conversation_locks_guard = asyncio.Lock()
_CONVERSATION_NOT_FOUND = (
    "Conversation introuvable ou expirée. Démarrez une nouvelle conversation."
)
_MAX_AUDIO_BYTES = 20 * 1024 * 1024
_SUPPORTED_AUDIO_SUFFIXES = {
    ".aac",
    ".flac",
    ".m4a",
    ".mp3",
    ".mp4",
    ".ogg",
    ".wav",
    ".webm",
}
_WHISPER_LANGUAGE_CODES = {
    Language.TUNISIAN_ARABIC: "ar",
    Language.FRENCH: "fr",
    Language.ENGLISH: "en",
}


def _create_conversation_service() -> ConversationService:
    provider = OllamaStructuredProvider.from_environment()
    return ConversationService(FinancialExtractionService(provider))


def _create_transcription_service(language: str | None) -> FasterWhisperTranscriptionService:
    return FasterWhisperTranscriptionService.from_environment(language=language)


def _create_speech_service() -> LocalSpeechSynthesisService:
    return LocalSpeechSynthesisService.from_environment()


async def _transcribe_audio_file(
    audio: UploadFile,
    language: Language = Language.UNKNOWN,
) -> TranscriptionResult:
    suffix = Path(audio.filename or "").suffix.casefold()
    if suffix not in _SUPPORTED_AUDIO_SUFFIXES:
        await audio.close()
        raise HTTPException(
            status_code=415,
            detail="Unsupported audio format. Use WAV, MP3, M4A, OGG, FLAC, AAC, or WebM.",
        )

    audio_bytes = await audio.read(_MAX_AUDIO_BYTES + 1)
    await audio.close()
    if not audio_bytes:
        raise HTTPException(status_code=422, detail="The uploaded audio file is empty.")
    if len(audio_bytes) > _MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Audio file exceeds the 20 MB upload limit.",
        )

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(audio_bytes)

        whisper_language = _WHISPER_LANGUAGE_CODES.get(language)
        transcription_service = _create_transcription_service(whisper_language)
        return await transcription_service.transcribe(
            temporary_path,
            language=whisper_language,
        )
    except TranscriptionConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except TranscriptionModelUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except EmptyTranscriptionError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except TranscriptionError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


async def _lock_for_conversation(
    conversation_id: UUID, *, create: bool
) -> asyncio.Lock:
    async with _conversation_locks_guard:
        if not create and _conversation_store.get(conversation_id) is None:
            raise HTTPException(
                status_code=404,
                detail=_CONVERSATION_NOT_FOUND,
            )
        return _conversation_locks.setdefault(conversation_id, asyncio.Lock())


@router.post(
    "/chat",
    response_model=ConversationTurnOutput,
    summary="Process a text turn with the local conversational assistant",
)
async def chat(turn: VoiceChatRequest) -> ConversationTurnOutput:
    is_new_conversation = turn.conversation_id is None
    conversation_id = turn.conversation_id or uuid4()
    lock = await _lock_for_conversation(
        conversation_id,
        create=is_new_conversation,
    )

    async with lock:
        if is_new_conversation:
            state = ConversationState(conversation_id=conversation_id)
        else:
            state = _conversation_store.get(conversation_id)
            if state is None:
                raise HTTPException(
                    status_code=404,
                    detail=_CONVERSATION_NOT_FOUND,
                )

        try:
            service = _create_conversation_service()
            result = await service.process_turn(
                ConversationTurnInput(message=turn.message, state=state)
            )
        except LLMProviderTimeout as error:
            raise HTTPException(
                status_code=504,
                detail="Ollama did not respond before the configured timeout.",
            ) from error
        except LLMProviderRateLimited as error:
            raise HTTPException(
                status_code=429,
                detail="Ollama is temporarily limiting requests.",
            ) from error
        except (
            LLMProviderNotConfigured,
            LLMProviderConfigurationError,
            LLMProviderUnavailable,
        ) as error:
            raise HTTPException(
                status_code=503,
                detail=str(error),
            ) from error
        except (LLMProviderInvalidResponse, StructuredExtractionError) as error:
            raise HTTPException(
                status_code=502,
                detail="Ollama returned an invalid financial extraction.",
            ) from error
        except LLMProviderError as error:
            raise HTTPException(
                status_code=502,
                detail="The local LLM provider could not process the request.",
            ) from error
        except ValueError as error:
            raise HTTPException(
                status_code=502,
                detail="The model returned an invalid conversation update.",
            ) from error

        if turn.response_language is not None:
            localize_reply(result, turn.response_language)
        _conversation_store.save(result.state)
        return result


@router.post(
    "/transcribe",
    response_model=TranscriptionResult,
    summary="Transcribe a local audio recording without analyzing it",
)
async def transcribe_audio(
    audio: UploadFile = File(...),
    language: Language = Form(default=Language.UNKNOWN),
) -> TranscriptionResult:
    return await _transcribe_audio_file(audio, language)


@router.post(
    "/audio",
    response_model=VoiceAudioResponse,
    summary="Transcribe a local audio recording and process the conversation",
)
async def chat_with_audio(
    audio: UploadFile = File(...),
    conversation_id: UUID | None = Form(default=None),
    language: Language = Form(default=Language.UNKNOWN),
    response_language: Literal["fr", "ar"] | None = Form(default=None),
) -> VoiceAudioResponse:
    transcription = await _transcribe_audio_file(audio, language)
    conversation = await chat(
        VoiceChatRequest(
            response_language=response_language,
            message=transcription.text,
            conversation_id=conversation_id,
        )
    )
    return VoiceAudioResponse(
        transcription=transcription,
        conversation=conversation,
    )


@router.post(
    "/speech",
    summary="Synthesize assistant text using the local operating-system voice",
    responses={200: {"content": {"audio/wav": {}}}},
)
async def synthesize_speech(request: SpeechRequest) -> Response:
    try:
        audio = await _create_speech_service().synthesize(
            request.text,
            request.language,
        )
    except SpeechSynthesisError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return Response(
        content=audio,
        media_type="audio/wav",
        headers={"Content-Disposition": 'inline; filename="assistant-response.wav"'},
    )


@router.get("/test")
def test_voice():
    return {
        "module": "VOICE",
        "status": "success",
        "message": "Comptable vocal fonctionne"
    }
