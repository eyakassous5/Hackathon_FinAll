"""Opérations sur les transactions, communes à tous les modules.

Le parcours d'une transaction :
    1. VOICE ou OCR comprend l'opération  -> create_transaction()  (statut "Pending")
    2. Baya vérifie et valide dans l'app   -> confirm_transaction() (statut "Confirmed")
    3. OCR rattache la photo de la facture -> add_evidence()        (justificatif)
    4. Le dashboard, l'assistant et Power BI ne comptent que les transactions confirmées.
"""
from backend.common import db
from backend.common.schemas import EvidenceCreate, TransactionCreate

_SELECT = """
    SELECT t.transaction_id, t.user_id, t.transaction_date, t.transaction_type,
           c.category_name AS category, t.amount_tnd::float AS amount_tnd, t.input_source,
           t.confirmation_status, t.evidence_status, t.payment_status, t.order_id
    FROM transactions t JOIN categories c ON c.category_id = t.category_id
"""


def list_categories(transaction_type: str | None = None) -> list[dict]:
    """Catégories disponibles. Utile pour le prompt du LLM : il doit choisir l'une d'elles."""
    if transaction_type:
        return db.query(
            "SELECT category_id, category_name, financial_type FROM categories "
            "WHERE financial_type = %s ORDER BY category_id",
            (transaction_type,),
        )
    return db.query("SELECT category_id, category_name, financial_type FROM categories ORDER BY category_id")


def category_id(name: str, transaction_type: str) -> int:
    """Nom de catégorie (insensible à la casse) -> identifiant.
    Si le nom est inconnu : 'Ventes produits' pour un revenu, 'Autres charges' pour une dépense."""
    rows = db.query(
        "SELECT category_id FROM categories WHERE LOWER(category_name) = LOWER(%s) AND financial_type = %s",
        (name.strip(), transaction_type),
    )
    if rows:
        return rows[0]["category_id"]
    fallback = "Ventes produits" if transaction_type == "Income" else "Autres charges"
    return db.query("SELECT category_id FROM categories WHERE category_name = %s", (fallback,))[0]["category_id"]


def create_transaction(tx: TransactionCreate) -> dict:
    """Enregistre une transaction en attente de confirmation par l'artisane."""
    category = category_id(tx.category, tx.transaction_type)
    rows = db.execute(
        """
        WITH inserted AS (
            INSERT INTO transactions (user_id, transaction_date, transaction_type, category_id,
                                      amount_tnd, input_source, payment_status, order_id)
            VALUES (%s, COALESCE(%s, CURRENT_DATE), %s, %s, %s, %s, %s, %s)
            RETURNING transaction_id, user_id, transaction_date, transaction_type, category_id,
                      amount_tnd, input_source, confirmation_status, evidence_status,
                      payment_status, order_id
        )
        SELECT i.transaction_id, i.user_id, i.transaction_date, i.transaction_type,
               c.category_name AS category, i.amount_tnd::float AS amount_tnd, i.input_source,
               i.confirmation_status, i.evidence_status, i.payment_status, i.order_id
        FROM inserted i JOIN categories c ON c.category_id = i.category_id
        """,
        (
            tx.user_id, tx.transaction_date, tx.transaction_type,
            category,
            tx.amount_tnd, tx.input_source, tx.payment_status, tx.order_id,
        ),
    )
    return rows[0]


def get_transaction(transaction_id: int) -> dict | None:
    rows = db.query(_SELECT + " WHERE t.transaction_id = %s", (transaction_id,))
    return rows[0] if rows else None


def list_transactions(user_id: int, status: str | None = None, limit: int = 50) -> list[dict]:
    """Dernières transactions d'une artisane ; status='Pending' pour celles à confirmer."""
    if status:
        return db.query(
            _SELECT + " WHERE t.user_id = %s AND t.confirmation_status = %s "
            "ORDER BY t.transaction_date DESC, t.transaction_id DESC LIMIT %s",
            (user_id, status, limit),
        )
    return db.query(
        _SELECT + " WHERE t.user_id = %s ORDER BY t.transaction_date DESC, t.transaction_id DESC LIMIT %s",
        (user_id, limit),
    )


def confirm_transaction(transaction_id: int) -> dict | None:
    """Baya a vérifié : la transaction entre dans les totaux."""
    db.execute(
        "UPDATE transactions SET confirmation_status = 'Confirmed' WHERE transaction_id = %s",
        (transaction_id,),
    )
    return get_transaction(transaction_id)


def delete_transaction(transaction_id: int) -> bool:
    """Baya refuse une transaction mal comprise (ses justificatifs partent avec)."""
    rows = db.execute("DELETE FROM transactions WHERE transaction_id = %s RETURNING transaction_id", (transaction_id,))
    return bool(rows)


def add_evidence(transaction_id: int, ev: EvidenceCreate) -> dict:
    """Rattache un justificatif et marque la transaction comme documentée."""
    rows = db.execute(
        """
        INSERT INTO evidence (transaction_id, evidence_type, evidence_date, verification_method)
        VALUES (%s, %s, COALESCE(%s, CURRENT_DATE), %s)
        RETURNING evidence_id, transaction_id, evidence_type, evidence_date, verification_method
        """,
        (transaction_id, ev.evidence_type, ev.evidence_date, ev.verification_method),
    )
    db.execute(
        "UPDATE transactions SET evidence_status = 'DocumentSupported' WHERE transaction_id = %s",
        (transaction_id,),
    )
    return rows[0]
