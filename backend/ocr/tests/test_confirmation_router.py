import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.main import app
import backend.ocr.router as ocr_router


class OCRConfirmationRouteTests(unittest.TestCase):
    def setUp(self) -> None:
        ocr_router.confirmation_records.clear()
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def payload(self) -> dict:
        return {
            "submission_id": str(uuid4()),
            "user_id": 1,
            "document_type": "Invoice",
            "currency": "TND",
            "transaction_date": date.today().isoformat(),
            "transaction_type": "Expense",
            "category": "Matières premières",
            "amount_tnd": 123.45,
            "paid_amount_tnd": 123.45,
            "payment_status": "Paid",
            "is_business_transaction": True,
        }

    def transaction(self) -> dict:
        return {
            "transaction_id": 17,
            "user_id": 1,
            "transaction_date": date.today(),
            "transaction_type": "Expense",
            "category": "Matières premières",
            "amount_tnd": 123.45,
            "input_source": "OCR",
            "confirmation_status": "Confirmed",
            "evidence_status": "NoDocument",
            "payment_status": "Paid",
            "order_id": None,
        }

    def mocks(self, create, confirm):
        return (
            patch("backend.ocr.router.db.is_configured", return_value=True),
            patch(
                "backend.ocr.router.tx.list_categories",
                return_value=[
                    {"category_name": "Matières premières", "financial_type": "Expense"}
                ],
            ),
            patch("backend.ocr.router.tx.create_transaction", side_effect=create),
            patch("backend.ocr.router.tx.confirm_transaction", side_effect=confirm),
        )

    def test_explicit_confirmation_creates_and_confirms_ocr_transaction(self) -> None:
        created = {"transaction_id": 17}
        confirmed = self.transaction()
        mocks = self.mocks(lambda _: created, lambda _: confirmed)
        with mocks[0], mocks[1], mocks[2] as create, mocks[3] as confirm:
            response = self.client.post("/ocr/confirm", json=self.payload())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["input_source"], "OCR")
        self.assertEqual(response.json()["confirmation_status"], "Confirmed")
        self.assertEqual(response.json()["evidence_status"], "NoDocument")
        request = create.call_args.args[0]
        self.assertEqual(request.payment_status, "Paid")
        self.assertEqual(request.input_source, "OCR")
        confirm.assert_called_once_with(17)

    def test_same_submission_key_is_idempotent_under_concurrent_requests(self) -> None:
        payload = self.payload()
        confirmed = self.transaction()
        mocks = self.mocks(lambda _: {"transaction_id": 17}, lambda _: confirmed)
        with mocks[0], mocks[1], mocks[2] as create, mocks[3] as confirm:
            with ThreadPoolExecutor(max_workers=2) as pool:
                responses = list(
                    pool.map(
                        lambda _: self.client.post("/ocr/confirm", json=payload),
                        range(2),
                    )
                )

        self.assertEqual([response.status_code for response in responses], [200, 200])
        create.assert_called_once()
        confirm.assert_called_once_with(17)

    def test_reused_key_with_changed_values_is_rejected(self) -> None:
        payload = self.payload()
        confirmed = self.transaction()
        mocks = self.mocks(lambda _: {"transaction_id": 17}, lambda _: confirmed)
        with mocks[0], mocks[1], mocks[2] as create, mocks[3]:
            first = self.client.post("/ocr/confirm", json=payload)
            changed = {**payload, "amount_tnd": 124.00, "paid_amount_tnd": 124.00}
            second = self.client.post("/ocr/confirm", json=changed)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 409)
        create.assert_called_once()

    def test_invalid_category_is_rejected_before_creation(self) -> None:
        payload = self.payload()
        mocks = self.mocks(lambda _: {"transaction_id": 17}, lambda _: self.transaction())
        with mocks[0], mocks[1], mocks[2] as create, mocks[3]:
            response = self.client.post(
                "/ocr/confirm",
                json={**payload, "category": "Loyer"},
            )

        self.assertEqual(response.status_code, 422)
        create.assert_not_called()

    def test_document_payment_and_amount_precision_are_restricted(self) -> None:
        valid = self.payload()
        for update in (
            {"document_type": "Receipt"},
            {"document_type": "Photo"},
            {"document_type": "Quote"},
            {"document_type": "DeliveryNote"},
            {"document_type": "PaymentSlip"},
            {"payment_status": "Partial"},
            {"payment_status": "Pending"},
            {"amount_tnd": 123.456, "paid_amount_tnd": 123.456},
            {"currency": "EUR"},
            {"is_business_transaction": False},
        ):
            with self.subTest(update=update):
                response = self.client.post("/ocr/confirm", json={**valid, **update})
                self.assertEqual(response.status_code, 422)

    def test_paid_amount_must_equal_invoice_total(self) -> None:
        response = self.client.post(
            "/ocr/confirm",
            json={**self.payload(), "paid_amount_tnd": 100.00},
        )

        self.assertEqual(response.status_code, 422)

    def test_invalid_transaction_date_is_rejected(self) -> None:
        response = self.client.post(
            "/ocr/confirm",
            json={**self.payload(), "transaction_date": "2026-99-99"},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
