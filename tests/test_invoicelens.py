import os
import tempfile
import unittest

from invoicelens import InvoiceExtractor, SchemaValidationError


class InvoiceLensTests(unittest.TestCase):
    def setUp(self):
        handle, self.database = tempfile.mkstemp(suffix=".sqlite3")
        os.close(handle)
        os.unlink(self.database)
        self.extractor = InvoiceExtractor(self.database)

    def tearDown(self):
        if os.path.exists(self.database):
            os.unlink(self.database)

    def test_complete_invoice_is_ready(self):
        result = self.extractor.extract("""
        Invoice #INV-2048
        From: Acme Services
        Date: 2026-12-22
        Total: INR 1250.00
        """)
        self.assertEqual(result["invoice_number"], "INV-2048")
        self.assertEqual(result["total"], 1250.0)
        self.assertEqual(result["status"], "ready")

    def test_partial_invoice_requires_review(self):
        result = self.extractor.extract("Invoice document with no visible account details")
        self.assertEqual(result["status"], "review-required")
        self.assertTrue(result["low_confidence_fields"])

    def test_short_document_is_rejected(self):
        with self.assertRaises(SchemaValidationError):
            self.extractor.extract("short")


if __name__ == "__main__":
    unittest.main()
