from pathlib import Path
from app.services.document_extraction import extract_document, SUPPORTED, MAX_BYTES

def test_supported_formats_include_office_and_ocr():
    assert {".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".png"}.issubset(SUPPORTED)
    assert MAX_BYTES == 50 * 1024 * 1024

def test_text_extraction(tmp_path: Path):
    file = tmp_path / "policy.txt"
    file.write_text("NEXUS document intelligence", encoding="utf-8")
    text, pages = extract_document(file, ".txt")
    assert text == "NEXUS document intelligence"
    assert pages == 0

def test_csv_extraction(tmp_path: Path):
    file = tmp_path / "records.csv"
    file.write_text("name,value\nAlpha,10\nBeta,20\n", encoding="utf-8")
    text, rows = extract_document(file, ".csv")
    assert "Alpha | 10" in text
    assert rows == 2
