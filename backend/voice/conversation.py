from backend.voice.dialogue_manager import DialogueManager
from backend.voice.extraction import FinancialExtractionService
from backend.voice.schemas import (
    ConversationState,
    ConversationTurnInput,
    ConversationTurnOutput,
)


class ConversationService:
    """Coordinate model extraction and dialogue state without persistence."""

    def __init__(
        self,
        extraction_service: FinancialExtractionService,
        dialogue_manager: DialogueManager | None = None,
    ) -> None:
        self._extraction_service = extraction_service
        self._dialogue_manager = dialogue_manager or DialogueManager()

    async def process_turn(
        self, turn: ConversationTurnInput
    ) -> ConversationTurnOutput:
        state = turn.state or ConversationState()
        extraction = await self._extraction_service.extract(
            message=turn.message,
            state=state,
        )
        result = self._dialogue_manager.apply(
            state=state,
            user_message=turn.message,
            extraction=extraction,
        )
        return ConversationTurnOutput(
            state=result.state,
            intent=extraction.intent,
            assistant_message=extraction.assistant_message,
            missing_information=result.missing_information,
            newly_confirmed_transactions=result.newly_confirmed_transactions,
            ready_to_persist=result.ready_to_persist,
        )
