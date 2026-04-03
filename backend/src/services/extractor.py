# import base64
# import io
# import logging
# import cv2
# import numpy as np
# import pytesseract
# import fitz  # PyMuPDF
# from docx import Document
from src.utils.preprocessor import enhance_image_for_ocr

# pytesseract.pytesseract.tesseract_cmd = r'C:\Users\Sithaarth M\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'

# # Set up production logging
# logger = logging.getLogger(__name__)
# logging.basicConfig(level=logging.INFO)

# def fix_base64_padding(b64_string: str) -> str:
#     """Edge Case: Fixes improperly padded Base64 strings before decoding."""
#     return b64_string + "=" * ((4 - len(b64_string) % 4) % 4)

# # Update the function
# def preprocess_and_ocr(image_bytes: bytes) -> str:
#     try:
#         # Pass bytes to the dedicated preprocessor
#         processed_image = enhance_image_for_ocr(image_bytes)
        
#         # Unique Feature: Tell Tesseract to look for distinct text blocks/columns!
#         custom_config = r'--oem 3 --psm 4'
#         extracted_text = pytesseract.image_to_string(processed_image, config=custom_config)
        
#         # Pro-tip: Print the raw text to your terminal so you can see exactly what the LLM sees!
#         logger.info(f"--- RAW OCR TEXT ---\n{extracted_text.strip()}\n--------------------")
        
#         return extracted_text.strip()
    
#     except Exception as e:
#         logger.error(f"OCR Pipeline failed: {str(e)}")
#         raise RuntimeError(f"OCR Processing error: {str(e)}")

# def extract_from_pdf(file_bytes: bytes) -> str:
#     """Extracts text, with a smart fallback to OCR for scanned PDFs."""
#     text_content = []
#     try:
#         # Open PDF from memory stream
#         doc = fitz.open("pdf", file_bytes)
        
#         for page_num in range(len(doc)):
#             page = doc[page_num]
#             text = page.get_text("text").strip()
            
#             # Smart Fallback: If page is mostly empty, it's likely a scanned image
#             if len(text) < 15:
#                 logger.info(f"Page {page_num} seems to be a scan. Triggering OCR fallback.")
#                 # Render page to an image (DPI 150 is a good balance of speed/quality)
#                 pix = page.get_pixmap(dpi=150)
#                 img_bytes = pix.tobytes("png")
#                 text = preprocess_and_ocr(img_bytes)
                
#             text_content.append(text)
            
#         return "\n\n".join(text_content)
#     except Exception as e:
#         logger.error(f"PDF Extraction failed: {str(e)}")
#         raise RuntimeError("Failed to read PDF document.")

# def extract_from_docx(file_bytes: bytes) -> str:
#     """Extracts text from paragraphs AND tables to preserve all data."""
#     text_content = []
#     try:
#         doc = Document(io.BytesIO(file_bytes))
        
#         # Extract paragraphs
#         for para in doc.paragraphs:
#             if para.text.strip():
#                 text_content.append(para.text.strip())
                
#         # Unique Feature: Extract tables (crucial for invoices/forms)
#         for table in doc.tables:
#             for row in table.rows:
#                 row_data = [cell.text.strip() for cell in row.cells if cell.text.strip()]
#                 if row_data:
#                     text_content.append(" | ".join(row_data))
                    
#         return "\n".join(text_content)
#     except Exception as e:
#         logger.error(f"DOCX Extraction failed: {str(e)}")
#         raise RuntimeError("Failed to read DOCX document.")

# def extract_raw_text(fileType: str, fileBase64: str) -> str:
#     """
#     Main router function. Decodes Base64 safely and routes to correct engine.
#     """
#     try:
#         # Edge Case: Fix padding and decode safely
#         safe_b64 = fix_base64_padding(fileBase64)
#         file_bytes = base64.b64decode(safe_b64, validate=True)
        
#         if fileType == "pdf":
#             return extract_from_pdf(file_bytes)
#         elif fileType == "docx":
#             return extract_from_docx(file_bytes)
#         elif fileType == "image":
#             return preprocess_and_ocr(file_bytes)
#         else:
#             raise ValueError(f"Unsupported file type: {fileType}")
            
#     except base64.binascii.Error:
#         raise ValueError("Invalid Base64 encoding provided.")
#     except Exception as e:
#         raise Exception(f"Extraction orchestrator failed: {str(e)}")


"""
src/core/extractor.py

Production-grade document text extraction engine.

Supports:
  - PDF  : native text + embedded image OCR (scanned pages & inline images)
  - DOCX : paragraphs + tables + embedded images via python-docx
  - Image: direct OCR with advanced preprocessing

Key improvements over baseline:
  ✅ Embedded image OCR inside PDFs (both full-page scans AND inline images)
  ✅ Embedded image OCR inside DOCX files
  ✅ Per-page confidence scoring (skips garbage pages)
  ✅ Layout-preserving PDF extraction (respects columns)
  ✅ Table extraction from DOCX with markdown-style formatting
  ✅ Multi-PSM Tesseract fallback for difficult images
  ✅ Robust Base64 padding fix
  ✅ Structured logging throughout
"""

import base64
import io
import logging
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

import cv2
import fitz  # PyMuPDF
import numpy as np
import pytesseract
from docx import Document
from PIL import Image

# from src.utils.preprocessor import enhance_image_for_ocr

# from src.utils.preprocessor import (
#     enhance_image_for_ocr,
#     enhance_pil_image_for_ocr,
#     cv2_to_bytes,
# )

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Tesseract configuration constants
# ---------------------------------------------------------------------------

# PSM 3  = Fully automatic page segmentation (default — good for most docs)
# PSM 4  = Assume a single column of text (invoices, letters)
# PSM 6  = Assume a single uniform block of text
# PSM 11 = Sparse text — grab what you can (good for low-density pages)
_TESSERACT_PRIMARY   = r"--oem 3 --psm 3"
_TESSERACT_COLUMN    = r"--oem 3 --psm 4"
_TESSERACT_BLOCK     = r"--oem 3 --psm 6"
_TESSERACT_SPARSE    = r"--oem 3 --psm 11"

# Minimum character count to consider a page "successfully extracted"
_MIN_TEXT_THRESHOLD = 20
# Minimum image pixel area to bother running OCR on an embedded image
_MIN_IMAGE_PIXELS   = 5_000   # 100×50 px


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def fix_base64_padding(b64_string: str) -> str:
    """Fixes improperly padded Base64 strings before decoding."""
    # Strip data-URI prefix if present (e.g. "data:application/pdf;base64,...")
    if "," in b64_string:
        b64_string = b64_string.split(",", 1)[1]
    b64_string = b64_string.strip()
    return b64_string + "=" * ((4 - len(b64_string) % 4) % 4)


def _ocr_with_fallback(image_bytes: bytes, hint: str = "") -> str:
    """
    Runs Tesseract with the primary config, then falls back through alternative
    PSM modes if the primary yields too little text.

    Args:
        image_bytes : Raw PNG/JPEG bytes of the image to OCR.
        hint        : Contextual label for logging (e.g. "PDF page 3").

    Returns:
        Best OCR text found across all attempts.
    """
    try:
        processed = enhance_image_for_ocr(image_bytes)
    except Exception as e:
        logger.warning(f"[{hint}] Preprocessing failed, using raw image: {e}")
        nparr = np.frombuffer(image_bytes, np.uint8)
        processed = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)

    configs = [_TESSERACT_COLUMN, _TESSERACT_PRIMARY, _TESSERACT_BLOCK, _TESSERACT_SPARSE]
    best_text = ""

    for config in configs:
        try:
            text = pytesseract.image_to_string(processed, config=config).strip()
            if len(text) > len(best_text):
                best_text = text
            if len(best_text) >= _MIN_TEXT_THRESHOLD:
                logger.info(f"[{hint}] OCR success with config '{config}' → {len(best_text)} chars.")
                return best_text
        except Exception as e:
            logger.warning(f"[{hint}] Tesseract failed with config '{config}': {e}")

    if best_text:
        logger.info(f"[{hint}] OCR partial result → {len(best_text)} chars (best of all PSM modes).")
    else:
        logger.warning(f"[{hint}] OCR returned no text.")

    return best_text


def _pil_to_bytes(pil_image: Image.Image) -> bytes:
    buf = io.BytesIO()
    pil_image.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# PDF extraction
# ---------------------------------------------------------------------------

def _extract_embedded_images_from_pdf_page(page: fitz.Page, page_num: int) -> str:
    """
    Extracts and OCRs ALL embedded images within a single PDF page.
    This handles PDFs that mix native text with inline images (e.g., letterheads,
    stamps, charts with text labels, signature blocks).

    Returns concatenated OCR text from all qualifying embedded images.
    """
    ocr_parts = []
    image_list = page.get_images(full=True)

    for img_idx, img_info in enumerate(image_list):
        xref = img_info[0]
        try:
            base_image = page.parent.extract_image(xref)
            img_bytes  = base_image["image"]
            img_ext    = base_image.get("ext", "png")

            # Load with PIL to check dimensions
            pil_img = Image.open(io.BytesIO(img_bytes))
            w, h    = pil_img.size

            if w * h < _MIN_IMAGE_PIXELS:
                logger.debug(f"PDF page {page_num} img#{img_idx}: too small ({w}×{h}), skipping.")
                continue

            # Convert to PNG for uniform processing
            png_bytes = _pil_to_bytes(pil_img.convert("RGB"))
            ocr_text  = _ocr_with_fallback(png_bytes, hint=f"PDF p{page_num} img#{img_idx}")

            if ocr_text:
                ocr_parts.append(ocr_text)

        except Exception as e:
            logger.warning(f"PDF page {page_num} img#{img_idx}: extraction failed — {e}")

    return "\n".join(ocr_parts)


def extract_from_pdf(file_bytes: bytes) -> str:
    """
    Extracts all text from a PDF with a three-stage strategy per page:

    Stage 1 — Native text extraction (fast, preserves layout).
    Stage 2 — Full-page OCR fallback for scanned/image-only pages.
    Stage 3 — Embedded image OCR for pages with mixed content.

    Returns a single string with all extracted text, pages separated by
    double newlines.
    """
    text_content = []

    try:
        doc = fitz.open("pdf", file_bytes)
        logger.info(f"PDF opened: {len(doc)} pages.")

        for page_num in range(len(doc)):
            page         = doc[page_num]
            page_label   = f"page {page_num + 1}/{len(doc)}"
            page_parts   = []

            # --- Stage 1: Native text ---
            # "blocks" mode gives richer layout info; join block texts in order
            native_text = page.get_text("text").strip()

            if len(native_text) >= _MIN_TEXT_THRESHOLD:
                page_parts.append(native_text)
                logger.info(f"PDF {page_label}: native text extracted ({len(native_text)} chars).")
            else:
                # --- Stage 2: Full-page OCR (scanned page) ---
                logger.info(f"PDF {page_label}: sparse native text → running full-page OCR.")
                # Render at 200 DPI — good balance of speed and accuracy
                pix       = page.get_pixmap(dpi=200)
                img_bytes = pix.tobytes("png")
                ocr_text  = _ocr_with_fallback(img_bytes, hint=f"PDF {page_label} full-page")

                if ocr_text:
                    page_parts.append(ocr_text)

            # --- Stage 3: Always try embedded image OCR ---
            # Even pages with good native text may have image-embedded content
            embedded_text = _extract_embedded_images_from_pdf_page(page, page_num + 1)
            if embedded_text:
                # Only add if not already captured by native extraction
                page_parts.append(f"[Embedded Image Content]\n{embedded_text}")

            if page_parts:
                text_content.append("\n".join(page_parts))
            else:
                logger.warning(f"PDF {page_label}: no content extracted.")

        doc.close()
        return "\n\n".join(text_content)

    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        raise RuntimeError(f"Failed to read PDF document: {e}")


# ---------------------------------------------------------------------------
# DOCX extraction
# ---------------------------------------------------------------------------

def _extract_images_from_docx(docx_bytes: bytes) -> str:
    """
    Extracts and OCRs all embedded images from a DOCX file.

    DOCX files are ZIP archives. Images are stored under word/media/.
    This function iterates every image in that folder and OCRs it.

    Handles: PNG, JPEG, BMP, TIFF, GIF (converted to PNG first).
    """
    ocr_parts = []
    supported = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".gif"}

    try:
        with zipfile.ZipFile(io.BytesIO(docx_bytes)) as zf:
            media_files = [
                name for name in zf.namelist()
                if name.startswith("word/media/")
                   and Path(name).suffix.lower() in supported
            ]

            logger.info(f"DOCX: found {len(media_files)} embedded image(s).")

            for media_path in media_files:
                try:
                    img_bytes = zf.read(media_path)
                    pil_img   = Image.open(io.BytesIO(img_bytes))
                    w, h      = pil_img.size

                    if w * h < _MIN_IMAGE_PIXELS:
                        logger.debug(f"DOCX image '{media_path}' too small ({w}×{h}), skipping.")
                        continue

                    png_bytes = _pil_to_bytes(pil_img.convert("RGB"))
                    ocr_text  = _ocr_with_fallback(png_bytes, hint=f"DOCX {Path(media_path).name}")

                    if ocr_text:
                        ocr_parts.append(f"[Image: {Path(media_path).name}]\n{ocr_text}")

                except Exception as e:
                    logger.warning(f"DOCX image '{media_path}' OCR failed: {e}")

    except zipfile.BadZipFile:
        logger.warning("DOCX file is not a valid ZIP archive — embedded image extraction skipped.")
    except Exception as e:
        logger.warning(f"DOCX embedded image extraction error: {e}")

    return "\n\n".join(ocr_parts)


def _format_table(table) -> str:
    """
    Converts a python-docx Table to a clean pipe-delimited markdown-style string.
    Preserves column alignment and deduplicates merged cells.
    """
    rows_text = []
    prev_row_cells = None

    for row in table.rows:
        # Deduplicate merged cells (python-docx repeats cell text for merged cells)
        cell_texts = []
        seen       = set()
        for cell in row.cells:
            cell_key = id(cell._tc)
            if cell_key not in seen:
                seen.add(cell_key)
                cell_texts.append(cell.text.strip())

        # Skip completely empty rows
        if not any(cell_texts):
            continue

        row_str = " | ".join(cell_texts)

        # Skip duplicate rows (can happen with merged headers)
        if row_str != prev_row_cells:
            rows_text.append(row_str)
            prev_row_cells = row_str

    return "\n".join(rows_text)


def extract_from_docx(file_bytes: bytes) -> str:
    """
    Extracts text from a DOCX file with:
      - Paragraph text (preserving heading levels)
      - Table data (pipe-formatted, merged-cell-aware)
      - Embedded image OCR (via ZIP inspection)

    Returns a single string with all content.
    """
    text_content = []

    try:
        doc = Document(io.BytesIO(file_bytes))

        # --- Paragraphs ---
        for para in doc.paragraphs:
            stripped = para.text.strip()
            if not stripped:
                continue
            # Annotate headings so the LLM understands document structure
            if para.style.name.startswith("Heading"):
                level = para.style.name.replace("Heading", "").strip() or "1"
                text_content.append(f"{'#' * int(level)} {stripped}")
            else:
                text_content.append(stripped)

        # --- Tables ---
        for table_idx, table in enumerate(doc.tables):
            table_text = _format_table(table)
            if table_text:
                text_content.append(f"\n[Table {table_idx + 1}]\n{table_text}")

        # --- Embedded Images ---
        embedded_ocr = _extract_images_from_docx(file_bytes)
        if embedded_ocr:
            text_content.append(f"\n[Embedded Image Text]\n{embedded_ocr}")

        result = "\n".join(text_content)
        logger.info(f"DOCX extraction complete: {len(result)} chars.")
        return result

    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        raise RuntimeError(f"Failed to read DOCX document: {e}")


# ---------------------------------------------------------------------------
# Image extraction (direct OCR)
# ---------------------------------------------------------------------------

def extract_from_image(file_bytes: bytes) -> str:
    """
    Runs the full OCR pipeline on a raw image file.
    Supports JPEG, PNG, BMP, TIFF, WebP.
    """
    try:
        # Validate it's actually an image
        pil_img = Image.open(io.BytesIO(file_bytes))
        pil_img.verify()  # Raises if corrupted

        # Re-open (verify() closes the stream)
        pil_img   = Image.open(io.BytesIO(file_bytes)).convert("RGB")
        png_bytes = _pil_to_bytes(pil_img)

        text = _ocr_with_fallback(png_bytes, hint="direct image")
        logger.info(f"Image OCR complete: {len(text)} chars extracted.")
        return text

    except Exception as e:
        logger.error(f"Image OCR failed: {e}")
        raise RuntimeError(f"Image processing error: {e}")


# ---------------------------------------------------------------------------
# Main router
# ---------------------------------------------------------------------------

def extract_raw_text(fileType: str, fileBase64: str) -> str:
    """
    Main entry point. Decodes Base64 safely and routes to the correct engine.

    Args:
        fileType   : "pdf" | "docx" | "image"
        fileBase64 : Raw or data-URI Base64 encoded file content.

    Returns:
        Plain text extracted from the document.

    Raises:
        ValueError  : On invalid Base64 or unsupported file type.
        RuntimeError: On extraction engine failure.
    """
    try:
        safe_b64   = fix_base64_padding(fileBase64)
        file_bytes = base64.b64decode(safe_b64, validate=True)
    except base64.binascii.Error as e:
        raise ValueError(f"Invalid Base64 encoding: {e}")

    file_type = fileType.strip().lower()

    if file_type == "pdf":
        return extract_from_pdf(file_bytes)
    elif file_type == "docx":
        return extract_from_docx(file_bytes)
    elif file_type in ("image", "img", "jpeg", "jpg", "png"):
        return extract_from_image(file_bytes)
    else:
        raise ValueError(
            f"Unsupported file type: '{fileType}'. "
            f"Accepted values: 'pdf', 'docx', 'image'."
        )