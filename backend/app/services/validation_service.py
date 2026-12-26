import io
from PIL import Image, ImageFilter
import numpy as np
from fastapi import HTTPException, UploadFile
from backend.app.core.config import MAX_IMAGE_SIZE_BYTES, MIN_IMAGE_DIM, MAX_IMAGE_DIM

SUPPORTED_MIME_TYPES = {
    "image/jpeg": "JPEG",
    "image/jpg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP"
}

def validate_and_process_image(file_bytes: bytes, filename: str = "upload.jpg"):
    """
    Validates uploaded file size, MIME type, decodability, dimensions, and visual clarity.
    Returns decoded PIL Image and quality metadata.
    """
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    if len(file_bytes) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"Image file size ({len(file_bytes) / (1024*1024):.1f}MB) exceeds the 10MB limit."
        )

    # Decode image with PIL
    try:
        img_buffer = io.BytesIO(file_bytes)
        img = Image.open(img_buffer)
        img.verify()
        # Re-open after verify
        img_buffer.seek(0)
        img = Image.open(img_buffer)
        img.load()
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail="The file could not be decoded as a valid image. Please upload a valid JPEG, PNG, or WebP photo."
        )

    fmt = (img.format or "").upper()
    if fmt not in ["JPEG", "JPG", "PNG", "WEBP", "MPO"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image format ({fmt}). Please upload a JPEG, PNG, or WebP photo."
        )

    w, h = img.size
    if w < MIN_IMAGE_DIM or h < MIN_IMAGE_DIM:
        raise HTTPException(
            status_code=400,
            detail=f"Image resolution ({w}x{h}) is too small. Please upload an image at least {MIN_IMAGE_DIM}x{MIN_IMAGE_DIM} pixels."
        )

    if w > MAX_IMAGE_DIM or h > MAX_IMAGE_DIM:
        # Resize down proportionally if exceeds maximum
        img.thumbnail((MAX_IMAGE_DIM, MAX_IMAGE_DIM), Image.Resampling.LANCZOS)
        w, h = img.size

    # Convert to standard RGB
    if img.mode != "RGB":
        img = img.convert("RGB")

    # Quality check: Laplacian sharpness metric
    gray = img.convert("L").resize((128, 128), Image.Resampling.BILINEAR)
    gray_array = np.array(gray, dtype=np.float32)
    laplacian = np.array(gray.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0])), dtype=np.float32)
    sharpness_score = float(np.var(laplacian))
    mean_brightness = float(gray_array.mean())
    contrast_score = float(gray_array.std())

    is_blurry = sharpness_score < 40.0

    return img, {
        "width": w,
        "height": h,
        "format": fmt,
        "sharpness_score": round(sharpness_score, 2),
        "is_blurry": is_blurry,
        "is_poorly_lit": mean_brightness < 35 or mean_brightness > 225 or contrast_score < 12,
        "mean_brightness": round(mean_brightness, 1),
        "contrast_score": round(contrast_score, 1)
    }
