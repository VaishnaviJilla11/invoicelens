import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from invoicelens import InvoiceExtractor, SchemaValidationError


app = FastAPI(title="InvoiceLens", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5175", "http://127.0.0.1:5175"],
    allow_methods=["*"],
    allow_headers=["*"],
)
extractor = InvoiceExtractor(os.getenv("INVOICELENS_DATABASE", "invoicelens.sqlite3"))


class ExtractRequest(BaseModel):
    text: str = Field(min_length=10, max_length=100000)


@app.get("/health")
def health():
    return {"status": "ok", "mode": "offline-regex"}


@app.post("/extract", status_code=201)
def extract(payload: ExtractRequest):
    try:
        return extractor.extract(payload.text)
    except SchemaValidationError as error:
        raise HTTPException(status_code=422, detail=str(error))


@app.get("/extractions/{extraction_id}")
def get_extraction(extraction_id: str):
    result = extractor.get_extraction(extraction_id)
    if not result:
        raise HTTPException(status_code=404, detail="Extraction not found")
    return result
