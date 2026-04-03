# import cv2
# import numpy as np
# import logging

# logger = logging.getLogger(__name__)
# import cv2
# import numpy as np
# import logging

# logger = logging.getLogger(__name__)

# def enhance_image_for_ocr(image_bytes: bytes) -> np.ndarray:
#     """
#     Enhanced for complex layouts (resumes, colored backgrounds).
#     Avoids aggressive thresholding that destroys white-on-black text.
#     """
#     try:
#         nparr = np.frombuffer(image_bytes, np.uint8)
#         img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

#         if img is None:
#             raise ValueError("Invalid image data provided for enhancement.")

#         # 1. Convert to grayscale (safest for all text colors)
#         gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

#         # 2. Slight contrast bump (makes text pop without destroying backgrounds)
#         # alpha = Contrast control (1.0-3.0), beta = Brightness control (0-100)
#         adjusted_contrast = cv2.convertScaleAbs(gray, alpha=1.2, beta=10)

#         return adjusted_contrast
#     except Exception as e:
#         logger.error(f"Image enhancement pipeline failed: {str(e)}")
#         raise RuntimeError(f"Failed to preprocess image: {str(e)}")

import cv2
import numpy as np
import logging
from PIL import Image, ImageEnhance, ImageFilter
import io

logger = logging.getLogger(__name__)


def _deskew_image(image: np.ndarray) -> np.ndarray:
    """
    Detects and corrects skew/rotation in scanned documents.
    Skewed text can dramatically reduce Tesseract accuracy.
    """
    try:
        coords = np.column_stack(np.where(image > 0))
        if len(coords) < 10:
            return image
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle

        # Only deskew if the angle is significant (avoids distorting straight docs)
        if abs(angle) < 0.5:
            return image

        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            image, M, (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE
        )
        logger.info(f"Deskew: corrected {angle:.2f}° rotation.")
        return rotated
    except Exception as e:
        logger.warning(f"Deskew failed, using original image: {e}")
        return image


def _remove_noise(image: np.ndarray) -> np.ndarray:
    """
    Non-local Means Denoising — best quality denoiser for text documents.
    Removes scanner/camera noise while preserving sharp text edges.
    """
    return cv2.fastNlMeansDenoising(image, h=10, templateWindowSize=7, searchWindowSize=21)


def _upscale_if_small(image: np.ndarray) -> np.ndarray:
    """
    Upscale small images to at least 300 DPI equivalent.
    Tesseract performs best on images where text height >= ~30px.
    """
    h, w = image.shape[:2]
    # Heuristic: if image is smaller than a typical A4 scan at 150 DPI
    if h < 1000 or w < 700:
        scale = 2.0
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        logger.info(f"Upscaled image by {scale}x to improve OCR accuracy.")
    return image


def _adaptive_threshold(gray: np.ndarray) -> np.ndarray:
    """
    Adaptive thresholding handles uneven lighting — critical for photos of docs.
    Better than global Otsu for real-world images with shadows.
    """
    # Use a large block size to handle wide lighting gradients
    return cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=31,
        C=10
    )



def enhance_image_for_ocr(image_bytes: bytes) -> np.ndarray:
    """
    Optimized for complex layouts (resumes, colored backgrounds).
    Avoids aggressive binarization that destroys white-on-black text.
    """
    try:
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            raise ValueError("Invalid image data.")

        # --- Stage 1: Upscale small images ---
        img = _upscale_if_small(img)

        # --- Stage 2: Grayscale conversion (Safest for mixed colors) ---
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # --- Stage 3: Deskew ---
        deskewed = _deskew_image(gray)

        # --- Stage 4: Gentle Contrast Boost (CLAHE) ---
        # This makes text pop without destroying colored backgrounds
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        contrast_enhanced = clahe.apply(deskewed)

        # We deliberately DO NOT use adaptive thresholding or binarization here.
        # Tesseract's LSTM engine reads high-contrast grayscale beautifully.

        return contrast_enhanced

    except Exception as e:
        logger.error(f"Image enhancement pipeline failed: {e}")
        raise RuntimeError(f"Failed to preprocess image: {e}")

def pil_image_to_cv2(pil_image: Image.Image) -> np.ndarray:
    """Convert a PIL Image to a cv2-compatible numpy array (BGR)."""
    return cv2.cvtColor(np.array(pil_image.convert("RGB")), cv2.COLOR_RGB2BGR)


def cv2_to_bytes(cv2_image: np.ndarray, fmt: str = ".png") -> bytes:
    """Encode a cv2 numpy array back to raw bytes."""
    success, buffer = cv2.imencode(fmt, cv2_image)
    if not success:
        raise RuntimeError("Failed to encode processed image back to bytes.")
    return buffer.tobytes()


def enhance_pil_image_for_ocr(pil_image: Image.Image) -> np.ndarray:
    """
    Convenience wrapper: accepts a PIL Image and runs the full enhancement pipeline.
    Used when extracting embedded images from PDFs/DOCX via Pillow.
    """
    buffer = io.BytesIO()
    pil_image.save(buffer, format="PNG")
    return enhance_image_for_ocr(buffer.getvalue())