from contextlib import contextmanager
from decimal import Decimal
import os
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.common import db, finance_v2
from backend.main import app


class FinanceGuardTests(unittest.TestCase):
    def test_v1_guard_does_not_open_a_connection(self):
        with patch.object(db, "LOCAL_V2", False), patch.object(db, "_connect") as connect:
            response = TestClient(app).get("/finance/v2/operations/1/balance", params={"user_id": 1})
            open_response = TestClient(app).get("/finance/v2/operations/open", params={"user_id": 1})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(open_response.status_code, 503)
        connect.assert_not_called()


@unittest.skipUnless(db.LOCAL_V2 and os.getenv("RIZ9I_LOCAL_PG_PASSWORD"), "Clone local V2 requis")
class FinanceLocalTests(unittest.TestCase):
    def setUp(self):
        conn = db._connect()
        self.addCleanup(conn.close)
        self.addCleanup(conn.rollback)
        self.conn = conn
        self.user_id = conn.execute(
            "INSERT INTO public.clients(client_name) VALUES ('Finance API test') RETURNING user_id"
        ).fetchone()["user_id"]
        self.categories = {
            item["financial_type"]: item["category_name"]
            for item in conn.execute("SELECT financial_type, category_name FROM public.categories")
        }

        @contextmanager
        def borrow_connection():
            with conn.transaction():
                yield conn

        connection_patch = patch.object(finance_v2, "connect", borrow_connection)
        connection_patch.start()
        self.addCleanup(connection_patch.stop)
        self.client = TestClient(app)

    def operation(self, kind, amount, **details):
        return {
            "request_key": str(uuid4()), "user_id": self.user_id, "transaction_date": "2026-12-07",
            "transaction_type": kind, "category": self.categories[kind], "amount_tnd": amount,
            "input_source": "Manual", **details,
        }

    def payment(self, amount, kind="Settlement"):
        return {
            "request_key": str(uuid4()), "payment_date": "2026-12-07",
            "amount_tnd": amount, "payment_kind": kind,
        }

    def confirm(self, operation, **extra):
        return self.client.post("/finance/v2/operations/confirm",
                                json={"operation": operation, "confirmed": True, **extra})

    def test_purchase_preview_confirmation_and_replay(self):
        purchase = self.operation("Expense", "135", input_source="OCR", payments=[self.payment("135")],
                                  counterparty_name="Fournisseur témoin", invoice_reference="INV-135")
        preview = self.client.post("/finance/v2/operations", json=purchase)
        self.assertEqual(preview.status_code, 200, preview.text)
        count = self.conn.execute("SELECT count(*) AS n FROM transactions WHERE user_id = %s", (self.user_id,))
        self.assertEqual(count.fetchone()["n"], 0)
        rejected = self.client.post("/finance/v2/operations/confirm", json={"operation": purchase})
        self.assertEqual(rejected.status_code, 422)
        first = self.confirm(purchase)
        self.assertEqual(first.status_code, 200, first.text)
        row = first.json()
        self.assertEqual(row["confirmation_status"], "Confirmed")
        self.assertEqual(row["settlement_status"], "Paid")
        self.assertEqual(Decimal(row["remaining_tnd"]), Decimal(0))
        self.assertEqual(self.confirm(purchase).json()["transaction_id"], row["transaction_id"])
        duplicate = purchase | {"request_key": str(uuid4()), "input_source": "Voice"}
        matches = self.client.post("/finance/v2/operations/duplicates", json=duplicate).json()
        self.assertEqual([m["transaction_id"] for m in matches], [row["transaction_id"]])
        self.assertEqual(self.confirm(duplicate).status_code, 409)
        self.assertEqual(self.confirm(purchase | {"amount_tnd": "136"}).status_code, 409)
        # A conflicting payment key rolls back even when the new transaction was inserted first.
        other = duplicate | {"invoice_reference": "INV-other", "amount_tnd": "140"}
        self.assertEqual(self.confirm(other).status_code, 409)
        self.assertIsNone(self.conn.execute(
            "SELECT 1 FROM transactions WHERE request_key = %s", (other["request_key"],)
        ).fetchone())

    def test_advance_successive_payment_and_overpayment(self):
        sale = self.operation("Income", "450", payments=[self.payment("150", "Advance")])
        result = self.confirm(sale)
        self.assertEqual(result.status_code, 200, result.text)
        row = result.json()
        self.assertEqual(Decimal(row["remaining_tnd"]), Decimal(300))
        base = f"/finance/v2/operations/{row['transaction_id']}"
        params = {"user_id": self.user_id}
        opened = self.client.get("/finance/v2/operations/open", params=params).json()
        self.assertEqual([item["transaction_id"] for item in opened], [row["transaction_id"]])
        self.assertEqual(Decimal(opened[0]["remaining_tnd"]), Decimal(300))
        sent = {"confirmed": True, "payment": self.payment("100")}
        for _ in range(2):
            response = self.client.post(f"{base}/payments", params=params, json=sent)
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(Decimal(response.json()["remaining_tnd"]), Decimal(200))
        self.assertEqual(self.client.post(
            f"{base}/payments", params=params, json={"confirmed": True, "payment": self.payment("200.001")}
        ).status_code, 409)
        self.assertEqual(len(self.client.get(f"{base}/payments", params=params).json()), 2)
        self.assertEqual(Decimal(self.client.get(f"{base}/balance", params=params).json()["remaining_tnd"]), Decimal(200))
        self.assertEqual(self.client.get(f"{base}/balance", params={"user_id": self.user_id + 1}).status_code, 404)

    def test_three_decimals_and_unknown_legacy(self):
        response = self.confirm(self.operation("Expense", "523.440", payments=[]))
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["amount_tnd"], "523.440")
        self.assertEqual(self.confirm(self.operation("Expense", "523.4401")).status_code, 422)
        history = self.conn.execute("""
            SELECT user_id, transaction_id FROM public.transactions
            WHERE payment_status = 'Partial' AND payment_history_verified_at IS NULL
        """).fetchall()
        self.assertEqual(len(history), 15)
        for row in history:
            base = f"/finance/v2/operations/{row['transaction_id']}"
            params = {"user_id": row["user_id"]}
            balance = self.client.get(f"{base}/balance", params=params).json()
            self.assertIsNone(balance["known_paid_tnd"])
            self.assertIsNone(balance["remaining_tnd"])
            self.assertEqual(balance["settlement_status"], "Unknown")
            self.assertEqual(self.client.post(
                f"{base}/payments", params=params, json={"confirmed": True, "payment": self.payment("1")}
            ).status_code, 409)
