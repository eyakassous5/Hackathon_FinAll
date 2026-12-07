"""Run a local browser session with a PostgreSQL transaction that always rolls back."""
from contextlib import contextmanager
from threading import RLock
from unittest.mock import patch
import sys

import uvicorn

from backend.common import db, finance_v2


def main(port: int) -> None:
    if not db.LOCAL_V2:
        raise SystemExit("Les tests navigateur requièrent PostgreSQL local V2.")
    connection = db._connect()
    lock = RLock()

    @contextmanager
    def request_transaction():
        with lock, connection.transaction():
            yield connection

    try:
        connection.execute("SELECT current_database()")
        with patch.object(db, "_connect", request_transaction), patch.object(
            finance_v2, "connect", request_transaction
        ):
            uvicorn.run("backend.main:app", host="127.0.0.1", port=port)
    finally:
        connection.rollback()
        connection.close()


if __name__ == "__main__":
    main(int(sys.argv[1]))
