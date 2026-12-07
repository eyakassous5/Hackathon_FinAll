"""Keep Voice's user-facing replies independent of transcription and extraction."""
from backend.voice.schemas import (
    ConversationStatus, ConversationTurnOutput, Intent, Language, MissingField,
)

_MISSING = {
    MissingField.TRANSACTION_TYPE: ("Est-ce un achat ou une vente ?", "هاذي شرية ولا بيعة؟"),
    MissingField.AMOUNT_TND: ("Quel est le montant en dinars ?", "قدّاش المبلغ بالدينار؟"),
    MissingField.CATEGORY_NAME: ("Que concerne cette opération ?", "على شنوة العملية؟"),
}
_INTENT = {
    Intent.GREETING: (
        "Bonjour Baya. Dis-moi ce que tu as acheté ou vendu.",
        "عسلامة باية. قلّي شنوة شريتي ولا بعتي.",
    ),
    Intent.CONSULT_TRANSACTIONS: (
        "Tu peux retrouver tes opérations dans Mon argent.",
        "تلقاي عملياتك في فلوسي.",
    ),
    Intent.CONSULT_BALANCE: (
        "Ouvre Mon argent pour voir tes ventes et tes achats.",
        "حلّي فلوسي باش تشوفي البيوعات والشرايات.",
    ),
}
_DEFAULT = (
    "Peux-tu préciser ce que tu as acheté ou vendu ?",
    "تنجم توضّحلي شنوة شريتي ولا بعتي؟",
)


def localize_reply(turn: ConversationTurnOutput, language: str) -> None:
    """Render an existing dialogue result using the requested interface language."""
    arabic = language == "ar"
    if turn.state.status == ConversationStatus.CANCELLED:
        message = ("D’accord, j’ai annulé l’opération.", "حاضر، لغيت العملية.")
    elif turn.ready_to_persist:
        message = ("Tu as confirmé l’opération.", "إنت أكّدت العملية.")
    elif turn.missing_information and turn.missing_information[0].fields:
        message = _MISSING[turn.missing_information[0].fields[0]]
    elif turn.state.status == ConversationStatus.WAITING_CONFIRMATION:
        message = ("Vérifie l’opération. Est-ce correct ?", "تثبّت من العملية. هكّا صحيح؟")
    else:
        message = _INTENT.get(turn.intent, _DEFAULT)
    turn.assistant_message = message[arabic]
    turn.state.language = Language.TUNISIAN_ARABIC if arabic else Language.FRENCH
    if turn.state.history and turn.state.history[-1].role == "assistant":
        turn.state.history[-1].content = turn.assistant_message
