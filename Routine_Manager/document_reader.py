"""
Read a prescription file (image or PDF) and return OCR lines.

Uses the existing ocr_engine for every page. PDFs are rendered with
pypdfium2 (pure pip install, no Poppler needed on Windows).
"""
import tempfile
from pathlib import Path

from Routine_Manager.ocr_engine import extract_prescription_text

IMAGE_TYPES = {".png", ".jpg", ".jpeg"}
MAX_PDF_PAGES = 4


def _failure(message):
    return {"success": False, "text": "", "lines": [], "confidence": 0,
            "needs_review": True, "warnings": [message]}


def read_prescription(file_path):
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix in IMAGE_TYPES:
        return extract_prescription_text(path)
    if suffix != ".pdf":
        return _failure("Unsupported file type. Upload a PNG, JPG or PDF.")

    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(str(path))
    except Exception as error:
        return _failure(f"Could not open this PDF: {error}")

    pages = min(len(pdf), MAX_PDF_PAGES)
    all_lines, warnings, confidences = [], [], []

    with tempfile.TemporaryDirectory() as folder:
        for index in range(pages):
            image = pdf[index].render(scale=2.5).to_pil()
            page_path = Path(folder) / f"page_{index + 1}.png"
            image.save(page_path)
            result = extract_prescription_text(page_path)
            warnings.extend(f"Page {index + 1}: {w}" for w in result["warnings"])
            for line in result["lines"]:
                line = dict(line)
                line["line_number"] = len(all_lines) + 1
                all_lines.append(line)
            if result["success"]:
                confidences.append(result["confidence"])

    if len(pdf) > MAX_PDF_PAGES:
        warnings.append(f"Only the first {MAX_PDF_PAGES} pages were read.")

    text = "\n".join(line["text"] for line in all_lines)
    confidence = round(sum(confidences) / len(confidences), 2) if confidences else 0
    return {
        "success": bool(text.strip()),
        "text": text,
        "lines": all_lines,
        "confidence": confidence,
        "needs_review": (not text.strip()) or confidence < 65
                        or any(line["needs_review"] for line in all_lines),
        "warnings": warnings,
    }
