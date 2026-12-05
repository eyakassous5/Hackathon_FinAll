import os
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

from backend.voice.schemas import ConversationState


_DEFAULT_TTL = timedelta(hours=24)


class ConversationStore:
    """Persist conversation state across requests, workers, and server reloads."""

    def __init__(
        self,
        database_path: Path,
        *,
        ttl: timedelta = _DEFAULT_TTL,
    ) -> None:
        self._database_path = database_path
        self._ttl = ttl

    @classmethod
    def from_environment(cls) -> "ConversationStore":
        configured_path = os.getenv("VOICE_CONVERSATION_DB")
        database_path = (
            Path(configured_path)
            if configured_path
            else Path(__file__).resolve().parents[2]
            / "data"
            / "voice_conversations.sqlite3"
        )
        return cls(database_path)

    def get(self, conversation_id: UUID) -> ConversationState | None:
        now = datetime.now(timezone.utc).timestamp()
        with closing(self._connect()) as connection:
            with connection:
                row = connection.execute(
                    """
                    SELECT state_json, expires_at
                    FROM voice_conversations
                    WHERE conversation_id = ?
                    """,
                    (str(conversation_id),),
                ).fetchone()
                if row is None:
                    return None
                if row[1] <= now:
                    connection.execute(
                        "DELETE FROM voice_conversations WHERE conversation_id = ?",
                        (str(conversation_id),),
                    )
                    return None
                return ConversationState.model_validate_json(row[0])

    def save(self, state: ConversationState) -> None:
        now = datetime.now(timezone.utc).timestamp()
        expires_at = now + self._ttl.total_seconds()
        with closing(self._connect()) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO voice_conversations (conversation_id, state_json, expires_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(conversation_id) DO UPDATE SET
                        state_json = excluded.state_json,
                        expires_at = excluded.expires_at
                    """,
                    (
                        str(state.conversation_id),
                        state.model_dump_json(),
                        expires_at,
                    ),
                )
                connection.execute(
                    "DELETE FROM voice_conversations WHERE expires_at <= ?",
                    (now,),
                )

    def _connect(self) -> sqlite3.Connection:
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._database_path, timeout=5)
        connection.execute("PRAGMA busy_timeout = 5000")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS voice_conversations (
                conversation_id TEXT PRIMARY KEY,
                state_json TEXT NOT NULL,
                expires_at REAL NOT NULL
            )
            """
        )
        connection.commit()
        return connection
