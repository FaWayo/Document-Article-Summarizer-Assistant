import io
import logging

from PyPDF2 import PdfReader

logger = logging.getLogger(__name__)


def load_pdf(file_bytes: bytes, filename: str) -> dict:
    """
    Extract text from PDF bytes.
    Returns: { "text": str, "title": str, "source": filename }
    """
    try:
        reader = PdfReader(io.BytesIO(file_bytes))

        if len(reader.pages) == 0:
            raise ValueError("The PDF appears to be empty.")

        pages = []
        for i, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text()
                if page_text:
                    pages.append(page_text)
            except Exception as e:
                logger.warning(f"Skipping page {i + 1}: {e}")

        full_text = "\n".join(pages)

        if not full_text.strip():
            raise ValueError(
                "No readable text found. The PDF may be a scanned image. "
                "Try a text-based PDF."
            )

        logger.info(
            f"Loaded PDF: {filename} | {len(reader.pages)} pages | {len(full_text)} chars"
        )
        return {
            "text": full_text[:12000],
            "title": filename,
            "source": filename,
            "type": "pdf",
        }

    except ValueError:
        raise
    except Exception as e:
        logger.error(f"Error reading PDF {filename}: {e}")
        raise ValueError(
            "Could not read the PDF. Make sure it's a valid, text-based PDF."
        )
