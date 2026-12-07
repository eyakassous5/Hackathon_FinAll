import unittest

from backend.voice.reply_language import localize_reply
from backend.voice.schemas import (
    ConversationMessage,
    ConversationState,
    ConversationStatus,
    ConversationTurnOutput,
    Intent,
    Language,
    MissingField,
    MissingInformation,
)


class ReplyLanguageTests(unittest.TestCase):
    def test_language_rewrites_arabizi_in_reply_and_history(self):
        for language, expected, text in (
            ("fr", Language.FRENCH, "Quel est le montant en dinars ?"),
            ("ar", Language.TUNISIAN_ARABIC, "قدّاش المبلغ بالدينار؟"),
        ):
            with self.subTest(language=language):
                result = ConversationTurnOutput(
                    state=ConversationState(
                        language=Language.MIXED,
                        status=ConversationStatus.COLLECTING_INFORMATION,
                        history=[ConversationMessage(role="assistant", content="9addech el montant?")],
                    ),
                    intent=Intent.CREATE_EXPENSE,
                    assistant_message="9addech el montant?",
                    missing_information=[
                        MissingInformation(transaction_index=0, fields=[MissingField.AMOUNT_TND]),
                    ],
                )
                localize_reply(result, language)
                self.assertEqual(result.assistant_message, text)
                self.assertEqual(result.state.history[-1].content, text)
                self.assertEqual(result.state.language, expected)
                self.assertFalse(result.ready_to_persist)
