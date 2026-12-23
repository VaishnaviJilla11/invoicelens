import re
import sqlite3
import uuid
from datetime import datetime


class SchemaValidationError(Exception):
    pass


class InvoiceExtractor:
    def __init__(self, database="invoicelens.sqlite3"):
        self.database = database
        self._initialize()

    def _connect(self):
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS extractions (
                    id TEXT PRIMARY KEY,
                    invoice_number TEXT,
                    vendor TEXT,
                    invoice_date TEXT,
                    total REAL,
                    currency TEXT,
                    status TEXT NOT NULL,
                    field_confidence TEXT NOT NULL,
                    raw_text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

    @staticmethod
    def _find(text, pattern, default=None, transform=None):
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if not match:
            return default, 0.2
        value = match.group(1).strip()
        if transform:
            try:
                value = transform(value)
            except (TypeError, ValueError):
                return default, 0.2
        return value, 0.92

    def extract(self, raw_text):
        if not raw_text or len(raw_text.strip()) < 10:
            raise SchemaValidationError("Document text is too short")

        invoice_number, invoice_confidence = self._find(
            raw_text, r"(?:invoice|bill)[\s#:-]+([A-Za-z0-9-]+)", "", str
        )
        vendor, vendor_confidence = self._find(
            raw_text, r"(?:from|vendor)[\s:-]+([^\n]+)", "", str
        )
        invoice_date, date_confidence = self._find(
            raw_text, r"(?:date|issued)[\s:-]+(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})",
            "", str,
        )
        total, total_confidence = self._find(
            raw_text,
            r"(?:total|amount)[\s:$₹€£-]*(?:INR|USD|EUR|GBP)?\s*([0-9]+(?:[,.][0-9]{2})?)",
            None,
            lambda value: float(value.replace(",", "")),
        )

        currency_match = re.search(r"(₹|INR|USD|EUR|GBP|\$)", raw_text, re.IGNORECASE)
        currency = "INR" if currency_match and currency_match.group(1).lower() in {"₹", "inr"} else "USD"
        confidence = {
            "invoice_number": round(invoice_confidence, 2),
            "vendor": round(vendor_confidence, 2),
            "invoice_date": round(date_confidence, 2),
            "total": round(total_confidence, 2),
        }

        low_confidence = [field for field, score in confidence.items() if score < 0.8]
        status = "review-required" if low_confidence or total is None else "ready"

        extraction_id = str(uuid.uuid4())
        created_at = datetime.utcnow().isoformat() + "Z"
        with self._connect() as connection:
            connection.execute("""
                INSERT INTO extractions
                (id, invoice_number, vendor, invoice_date, total, currency, status,
                 field_confidence, raw_text, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                extraction_id, invoice_number or None, vendor or None, invoice_date or None,
                total, currency, status, repr(confidence), raw_text, created_at,
            ))

        return {
            "id": extraction_id,
            "invoice_number": invoice_number or None,
            "vendor": vendor or None,
            "invoice_date": invoice_date or None,
            "total": total,
            "currency": currency,
            "status": status,
            "field_confidence": confidence,
            "low_confidence_fields": low_confidence,
            "created_at": created_at,
        }

    def get_extraction(self, extraction_id):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, invoice_number, vendor, invoice_date, total, currency, status, field_confidence, created_at FROM extractions WHERE id = ?",
                (extraction_id,),
            ).fetchone()
        if not row:
            return None
        result = dict(row)
        result["field_confidence"] = dict(__import__("ast").literal_eval(result["field_confidence"]))
        return result
