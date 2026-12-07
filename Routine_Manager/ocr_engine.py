
import os
from pathlib import Path
from collections import defaultdict

import pytesseract
from PIL import (
    Image,
    ImageEnhance,
    ImageFilter,
    ImageOps
)
from pytesseract import Output


def _configure_tesseract():
    """
    Locate Tesseract without hardcoding one machine.
    Order: TESSERACT_CMD env var -> default Windows install -> system PATH
    (Linux / Docker / Render).
    """
    configured = os.getenv("TESSERACT_CMD", "").strip()
    windows_default = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

    if configured:
        pytesseract.pytesseract.tesseract_cmd = configured
    elif os.name == "nt" and Path(windows_default).exists():
        pytesseract.pytesseract.tesseract_cmd = windows_default


_configure_tesseract()


def preprocess_image(image):
    """Improve prescription image readability before OCR."""

    image = ImageOps.exif_transpose(image)
    image = image.convert("RGB")
    image = ImageOps.grayscale(image)

    # Upscale smaller images
    if image.width < 1500:
        scale = 1500 / image.width
        image = image.resize(
            (1500, int(image.height * scale)),
            Image.Resampling.LANCZOS
        )

    image = ImageEnhance.Contrast(image).enhance(1.7)
    image = ImageEnhance.Sharpness(image).enhance(1.5)
    image = image.filter(ImageFilter.MedianFilter(size=3))

    return image


def extract_prescription_text(file_path):
    """
    Extract prescription text while preserving line structure.

    Returns:
        success
        text
        lines
        confidence
        needs_review
        warnings
    """

    file_path = Path(file_path)

    if not file_path.exists():
        return {
            "success": False,
            "text": "",
            "lines": [],
            "confidence": 0,
            "needs_review": True,
            "warnings": ["Prescription image was not found."]
        }

    try:
        with Image.open(file_path) as original:
            processed_image = preprocess_image(original)

        ocr_data = pytesseract.image_to_data(
            processed_image,
            output_type=Output.DICT,
            config="--oem 3 --psm 6"
        )

        grouped_lines = defaultdict(list)

        # Group words belonging to the same OCR line
        for index, word in enumerate(ocr_data["text"]):

            word = word.strip()

            if not word:
                continue

            try:
                confidence = float(ocr_data["conf"][index])
            except (ValueError, TypeError):
                continue

            if confidence < 0:
                continue

            line_key = (
                ocr_data["page_num"][index],
                ocr_data["block_num"][index],
                ocr_data["par_num"][index],
                ocr_data["line_num"][index]
            )

            grouped_lines[line_key].append({
                "word": word,
                "confidence": confidence,
                "left": ocr_data["left"][index],
                "top": ocr_data["top"][index],
                "width": ocr_data["width"][index],
                "height": ocr_data["height"][index]
            })

        extracted_lines = []
        all_confidences = []
        warnings = []

        for line_number, words in enumerate(
            grouped_lines.values(), start=1
        ):

            line_text = " ".join(
                item["word"] for item in words
            )

            line_confidence = sum(
                item["confidence"] for item in words
            ) / len(words)

            all_confidences.extend(
                item["confidence"] for item in words
            )

            line_data = {
                "line_number": line_number,
                "text": line_text,
                "confidence": round(line_confidence, 2),
                "needs_review": line_confidence < 65,
                "position": {
                    "left": min(item["left"] for item in words),
                    "top": min(item["top"] for item in words),
                    "width": max(
                        item["left"] + item["width"]
                        for item in words
                    ) - min(item["left"] for item in words),
                    "height": max(
                        item["top"] + item["height"]
                        for item in words
                    ) - min(item["top"] for item in words)
                }
            }

            extracted_lines.append(line_data)

            if line_confidence < 65:
                warnings.append(
                    f"Line {line_number} has low OCR confidence."
                )

        extracted_text = "\n".join(
            line["text"] for line in extracted_lines
        )

        average_confidence = (
            sum(all_confidences) / len(all_confidences)
            if all_confidences else 0
        )

        if not extracted_text.strip():
            warnings.append("No readable text detected.")

        if average_confidence < 65:
            warnings.append(
                "Overall OCR confidence is low. Review required."
            )

        return {
            "success": bool(extracted_text.strip()),
            "text": extracted_text,
            "lines": extracted_lines,
            "confidence": round(average_confidence, 2),
            "needs_review": (
                not extracted_text.strip()
                or average_confidence < 65
                or any(
                    line["needs_review"]
                    for line in extracted_lines
                )
            ),
            "warnings": warnings
        }

    except Exception as error:
        return {
            "success": False,
            "text": "",
            "lines": [],
            "confidence": 0,
            "needs_review": True,
            "warnings": [f"OCR processing failed: {error}"]
        }
