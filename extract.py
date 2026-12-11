from pathlib import Path

import pymupdf

MIN_TEXT_CHARS = 50
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}


def _ocr_image_bytes(data: bytes) -> str:
    try:
        import io

        import pytesseract
        from PIL import Image
    except ImportError:
        return ""
    image = Image.open(io.BytesIO(data))
    return pytesseract.image_to_string(image, lang="hun+eng")


def extract_text(path: Path) -> str:
    """Szöveget ad vissza a fájlból; szkennelt/képes fájlnál OCR-rel próbálkozik."""
    ext = path.suffix.lower()

    if ext in IMAGE_EXTS:
        return _ocr_image_bytes(path.read_bytes())

    with pymupdf.open(path) as doc:
        text = "\n".join(page.get_text() for page in doc)
        if len(text.strip()) >= MIN_TEXT_CHARS:
            return text
        # nincs szövegréteg: oldalak renderelése és OCR
        parts = [
            _ocr_image_bytes(page.get_pixmap(dpi=200).tobytes("png"))
            for page in doc
        ]
    return "\n".join(parts)
