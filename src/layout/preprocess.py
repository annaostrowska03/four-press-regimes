"""Image preprocessing before layout detection and OCR (Phase 1 pipeline, step 1).

Each step is optional so that OCR can be compared with and without it.
"""
import cv2
import numpy as np


def to_gray(img: np.ndarray) -> np.ndarray:
    return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def denoise(gray: np.ndarray, strength: int = 10) -> np.ndarray:
    """Non-local means: removes paper grain and speckle, keeps letter edges."""
    return cv2.fastNlMeansDenoising(gray, None, h=strength, templateWindowSize=7,
                                    searchWindowSize=21)


def enhance_contrast(gray: np.ndarray, clip: float = 2.0, tile: int = 8) -> np.ndarray:
    """CLAHE: local contrast, so faded and dark parts of a page both become readable."""
    return cv2.createCLAHE(clipLimit=clip, tileGridSize=(tile, tile)).apply(gray)


def binarize(gray: np.ndarray, block: int = 51, c: int = 15) -> np.ndarray:
    """Adaptive (local) threshold: copes with uneven lighting and yellowed paper."""
    block = block if block % 2 else block + 1
    return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, block, c)


def deskew_angle(binary: np.ndarray, max_angle: float = 5.0, step: float = 0.25,
                 work_width: int = 800) -> float:
    """Angle (degrees) to pass to `rotate` to straighten the text lines.

    Projection profile: text lines are straight when the row sums of ink are most
    "striped" (highest variance). Robust to pictures and rules, unlike a bounding
    rectangle of all dark pixels.
    """
    scale = min(1.0, work_width / binary.shape[1])
    small = cv2.resize(binary, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    ink = (small < 128).astype(np.float32)
    if ink.sum() < 50:
        return 0.0
    best, best_score = 0.0, -1.0
    for angle in np.arange(-max_angle, max_angle + step / 2, step):
        h, w = ink.shape
        m = cv2.getRotationMatrix2D((w / 2, h / 2), float(angle), 1.0)
        rows = cv2.warpAffine(ink, m, (w, h), flags=cv2.INTER_NEAREST).sum(axis=1)
        score = float(np.var(rows))
        if score > best_score + 1e-9:
            best, best_score = float(angle), score
    return round(best, 2)


def rotate(img: np.ndarray, angle: float) -> np.ndarray:
    if not angle:
        return img
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    return cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_CUBIC, borderValue=255)


def preprocess(img: np.ndarray, steps=("gray", "denoise", "contrast")) -> np.ndarray:
    """Apply the chosen steps in a fixed order: gray, denoise, contrast, binarize."""
    out = to_gray(img)
    if "denoise" in steps:
        out = denoise(out)
    if "contrast" in steps:
        out = enhance_contrast(out)
    if "binarize" in steps:
        out = binarize(out)
    return out


def crop(img: np.ndarray, box, pad: int = 4) -> np.ndarray:
    """Crop (x, y, w, h) with a small margin, clipped to the image."""
    x, y, w, h = (int(round(v)) for v in box)
    H, W = img.shape[:2]
    return img[max(0, y - pad):min(H, y + h + pad), max(0, x - pad):min(W, x + w + pad)]
