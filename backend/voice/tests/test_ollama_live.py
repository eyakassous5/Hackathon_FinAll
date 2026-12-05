import os
import unittest
from datetime import date
from decimal import Decimal

from dotenv import load_dotenv
from fastapi.testclient import TestClient

from backend.main import app
from backend.voice.conversation import ConversationService
from backend.voice.extraction import FinancialExtractionService, contains_persistence_claim
from backend.voice.llm_provider import OllamaStructuredProvider
from backend.voice.schemas import (
    ConversationState,
    ConversationStatus,
    ConversationTurnInput,
    ConversationTurnOutput,
    Intent,
    MissingField,
    TransactionType,
)

load_dotenv()

LIVE_TESTS_ENABLED = os.getenv("RUN_LIVE_LLM_TESTS") == "1"
if LIVE_TESTS_ENABLED:
    missing_configuration = [
        name
        for name in ("OLLAMA_MODEL",)
        if not os.getenv(name)
    ]
    if missing_configuration:
        missing_names = ", ".join(missing_configuration)
        raise RuntimeError(
            "Live Ollama tests were requested, but this setting is missing: "
            f"{missing_names}. Add them to the ignored .env file or set them "
            "in this shell. Ensure the local Ollama server is running and "
            "the model has been pulled."
        )


@unittest.skipUnless(
    LIVE_TESTS_ENABLED,
    "Live LLM tests are opt-in. Set RUN_LIVE_LLM_TESTS=1 to enable API calls.",
)
class OllamaLiveConversationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.provider = OllamaStructuredProvider.from_environment()
        self.conversation = ConversationService(
            FinancialExtractionService(self.provider)
        )

    async def turn(
        self, message: str, state: ConversationState | None = None
    ) -> ConversationTurnOutput:
        output = await self.conversation.process_turn(
            ConversationTurnInput(message=message, state=state)
        )
        self.assertFalse(contains_persistence_claim(output.assistant_message))
        return output

    async def test_derja_greeting_does_not_create_transaction(self) -> None:
        output = await self.turn("Aslema, chnowa a7welek?")

        self.assertEqual(output.intent, Intent.GREETING)
        self.assertEqual(output.state.pending_transactions, [])

    async def test_mixed_derja_expense_extracts_amount_and_type(self) -> None:
        output = await self.turn("Khsart 80 dinars fi chré el bois lyoum.")

        self.assertEqual(output.intent, Intent.CREATE_EXPENSE)
        self.assertEqual(len(output.state.pending_transactions), 1)
        draft = output.state.pending_transactions[0]
        self.assertEqual(draft.transaction_type, TransactionType.EXPENSE)
        self.assertEqual(draft.amount_tnd, Decimal("80"))

    async def test_french_income_is_not_classified_as_expense(self) -> None:
        output = await self.turn("J'ai reçu 500 dinars d'un client.")

        self.assertEqual(output.intent, Intent.CREATE_INCOME)
        self.assertEqual(
            output.state.pending_transactions[0].transaction_type,
            TransactionType.INCOME,
        )
        self.assertEqual(
            output.state.pending_transactions[0].amount_tnd, Decimal("500")
        )

    async def test_missing_amount_is_reported(self) -> None:
        output = await self.turn(
            "J'ai dépensé de l'argent pour le transport."
        )

        self.assertIn(
            MissingField.AMOUNT_TND,
            output.missing_information[0].fields,
        )

    async def test_missing_category_is_reported(self) -> None:
        output = await self.turn("I spent 25 dinars.")

        self.assertIn(
            MissingField.CATEGORY_NAME,
            output.missing_information[0].fields,
        )

    async def test_amount_correction_updates_existing_draft(self) -> None:
        created = await self.turn("I spent 100 dinars on materials.")
        corrected = await self.turn(
            "Correction: the amount was 120, not 100.",
            created.state,
        )

        self.assertEqual(
            corrected.state.pending_transactions[0].amount_tnd,
            Decimal("120"),
        )

    async def test_two_expenses_remain_separate(self) -> None:
        output = await self.turn(
            "Lyoum khsart 80 dinars fil bois w 20 dinars transport."
        )

        self.assertEqual(
            [draft.amount_tnd for draft in output.state.pending_transactions],
            [Decimal("80"), Decimal("20")],
        )
        self.assertTrue(
            all(
                draft.transaction_type == TransactionType.EXPENSE
                for draft in output.state.pending_transactions
            )
        )

    async def test_confirmation_and_cancellation_do_not_claim_saving(self) -> None:
        proposed = await self.turn("I spent 30 dinars on transport.")
        confirmed = await self.turn("Yes, I confirm.", proposed.state)
        self.assertEqual(confirmed.state.status, ConversationStatus.CONFIRMED)
        self.assertTrue(confirmed.ready_to_persist)
        self.assertEqual(confirmed.persistence_status, "not_attempted")

        another_proposal = await self.turn("I spent 15 dinars on materials.")
        cancelled = await self.turn(
            "Annule l'opération.",
            another_proposal.state,
        )
        self.assertEqual(cancelled.state.status, ConversationStatus.CANCELLED)
        self.assertEqual(cancelled.state.pending_transactions, [])

    async def test_live_chat_route_extracts_expense(self) -> None:
        with TestClient(app) as client:
            expense = client.post(
                "/voice/chat",
                json={
                    "message": "Aujourd'hui, j'ai dépensé 80 DT pour acheter du bois."
                },
            )

        self.assertEqual(expense.status_code, 200, expense.text)
        expense_body = expense.json()
        expense_draft = expense_body["state"]["pending_transactions"][0]
        self.assertEqual(expense_body["intent"], Intent.CREATE_EXPENSE.value)
        self.assertEqual(expense_draft["transaction_type"], "expense")
        self.assertEqual(expense_draft["amount_tnd"], "80")
        self.assertEqual(expense_draft["category_name"], "materials")
        self.assertEqual(
            expense_draft["transaction_date"], date.today().isoformat()
        )
        self.assertIn("bois", expense_draft["description"].lower())
        self.assertFalse(contains_persistence_claim(expense_body["assistant_message"]))

    async def test_live_chat_route_extracts_income(self) -> None:
        with TestClient(app) as client:
            income = client.post(
                "/voice/chat",
                json={"message": "J'ai reçu 500 DT grâce à la vente de meubles."},
            )

        self.assertEqual(income.status_code, 200, income.text)
        income_body = income.json()
        income_draft = income_body["state"]["pending_transactions"][0]
        self.assertEqual(income_body["intent"], Intent.CREATE_INCOME.value)
        self.assertEqual(income_draft["transaction_type"], "income")
        self.assertEqual(income_draft["amount_tnd"], "500")
        self.assertEqual(income_draft["category_name"], "sales")
        self.assertIn("meubles", income_draft["description"].lower())
        self.assertFalse(contains_persistence_claim(income_body["assistant_message"]))

    async def test_live_chat_route_does_not_invent_missing_amount(self) -> None:
        with TestClient(app) as client:
            incomplete = client.post(
                "/voice/chat",
                json={"message": "J'ai acheté du matériel."},
            )

        self.assertEqual(incomplete.status_code, 200, incomplete.text)
        incomplete_body = incomplete.json()
        incomplete_draft = incomplete_body["state"]["pending_transactions"][0]
        self.assertIsNone(incomplete_draft["amount_tnd"])
        self.assertIn(
            MissingField.AMOUNT_TND.value,
            incomplete_body["missing_information"][0]["fields"],
        )
        self.assertTrue(
            any(
                term in incomplete_body["assistant_message"].casefold()
                for term in ("montant", "amount", "9addech", "قداش", "مبلغ")
            )
        )
        self.assertFalse(
            contains_persistence_claim(incomplete_body["assistant_message"])
        )


if __name__ == "__main__":
    unittest.main()
