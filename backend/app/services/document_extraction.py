from pathlib import Path
import csv, io

SUPPORTED = {".pdf", ".docx", ".xlsx", ".pptx", ".txt", ".csv", ".md", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
MAX_BYTES = 50 * 1024 * 1024

def extract_document(path: Path, extension: str) -> tuple[str, int]:
    ext = extension.lower()
    if ext in {".txt", ".md"}: return path.read_text(encoding="utf-8", errors="replace"), 0
    if ext == ".csv":
        with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
            rows = list(csv.reader(f))
        return "\n".join(" | ".join(row) for row in rows), max(0, len(rows)-1)
    if ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
        from PIL import Image
        import pytesseract
        return pytesseract.image_to_string(Image.open(path)), 1
    if ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        texts = [page.extract_text() or "" for page in reader.pages]
        if not any(t.strip() for t in texts):
            import fitz, pytesseract
            from PIL import Image
            pdf = fitz.open(str(path))
            texts = [pytesseract.image_to_string(Image.frombytes("RGB", [pix.width, pix.height], pix.samples)) for p in pdf for pix in [p.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)]]
        return "\n\n".join(texts), len(reader.pages)
    if ext == ".docx":
        from docx import Document as DocxDocument
        doc = DocxDocument(str(path))
        chunks = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            chunks.extend(" | ".join(cell.text for cell in row.cells) for row in table.rows)
        return "\n".join(chunks), 0
    if ext == ".xlsx":
        from openpyxl import load_workbook
        wb = load_workbook(path, read_only=True, data_only=True)
        chunks=[]; count=0
        for ws in wb.worksheets:
            chunks.append(f"[Sheet: {ws.title}]")
            for row in ws.iter_rows(values_only=True):
                vals=[str(v) if v is not None else "" for v in row]
                if any(vals): chunks.append(" | ".join(vals)); count += 1
        wb.close(); return "\n".join(chunks), count
    if ext == ".pptx":
        from pptx import Presentation
        prs = Presentation(str(path)); chunks=[]
        for i, slide in enumerate(prs.slides, 1):
            chunks.append(f"[Slide {i}]")
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False) and shape.text.strip(): chunks.append(shape.text)
                if getattr(shape, "has_table", False):
                    for row in shape.table.rows: chunks.append(" | ".join(c.text for c in row.cells))
        return "\n".join(chunks), len(prs.slides)
    raise ValueError(f"Unsupported document type: {ext}")
