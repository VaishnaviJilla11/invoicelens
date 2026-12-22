# InvoiceLens

InvoiceLens is an offline document extraction and human-review demo. It extracts a strict set of invoice fields, reports confidence per field, stores extractions, and routes uncertain documents to review.

## Features

- Strict extraction schema
- Per-field confidence scores
- Human-review routing
- SQLite extraction history
- Low-confidence and malformed-document handling
- FastAPI and OpenAPI documentation

## Stack

- Python 3.9+
- FastAPI
- SQLite
- Uvicorn

The offline demo uses transparent regex extraction. OCR and a real vision model can replace the adapter in a production implementation; this repository does not pretend that regex is OCR.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]"
uvicorn app:app --reload
```

Open:

- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

## Example

```bash
curl -X POST http://127.0.0.1:8000/extract \
  -H 'Content-Type: application/json' \
  -d '{"text":"Invoice #INV-2048\nFrom: Acme Services\nDate: 2026-12-22\nTotal: INR 1250.00"}'
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Limitations

- No OCR, image preprocessing, or trained extraction model in the demo.
- Layouts outside the labeled patterns are likely to require review.
- Review decisions are not yet persisted as a separate audit workflow.
