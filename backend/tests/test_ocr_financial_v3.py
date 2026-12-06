import unittest
from decimal import Decimal
from backend.ocr.financial_parser import extract_financial_fields, extract_total_tnd

class FinancialParserTests(unittest.TestCase):
    def test_sale(self):
        r = extract_financial_fields('Date\n14/1+/2026\nTotal :\n450,000 DT\nAcompte :\n150,000 DT\nReste/S0lde: 300,000 DT.\n30/11/2026\nà payer avant le:')
        self.assertEqual(r['total_tnd'], Decimal('450'))
        self.assertEqual(r['paid_amount_tnd'], Decimal('150'))
        self.assertEqual(r['remaining_amount_tnd'], Decimal('300'))
        self.assertEqual(r['payment_status'], 'Partial')
        self.assertIsNone(r['transaction_date'])
        self.assertEqual(r['due_date'], '2026-11-30')

    def test_ticket(self):
        r = extract_financial_fields('05-12-26\nNONTANT : 523,440 TND\nREÇU : 300,000\nRESTE : 223,440')
        self.assertEqual(r['total_tnd'], Decimal('523.440'))
        self.assertEqual(r['paid_amount_tnd'], Decimal('300'))
        self.assertEqual(r['payment_status'], 'Partial')
        self.assertEqual(r['transaction_date'], '2026-12-05')

    def test_simple(self):
        self.assertEqual(extract_total_tnd('TOTAL TTC\n135.000 DT'), Decimal('135'))

    def test_arabic(self):
        self.assertEqual(extract_total_tnd('المجموع : ٩٢٫٧٥٠ د.ت'), Decimal('92.750'))

    def test_foreign(self):
        self.assertIsNone(extract_total_tnd('TOTAL TTC : 20 EUR'))

    def test_mixed(self):
        self.assertIsNone(extract_total_tnd('FACTURE F001\nTICKET 78452\nTOTAL TTC : 20 DT'))

    def test_inconsistent(self):
        r = extract_financial_fields('TOTAL : 450 DT\nACOMPTE : 150 DT\nRESTE : 200 DT')
        self.assertIsNone(r['payment_status'])
        self.assertIsNone(r['paid_amount_tnd'])

    def test_two_dates(self):
        r = extract_financial_fields('Date : 14/11/2026\nDate échéance : 30/11/2026')
        self.assertEqual(r['transaction_date'], '2026-11-14')
        self.assertEqual(r['due_date'], '2026-11-30')

if __name__ == '__main__':
    unittest.main()
