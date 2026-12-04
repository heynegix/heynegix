"""Extract the original monochrome avatar onto a clean transparent RGBA canvas."""

from __future__ import annotations

import base64
import io
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

AVATAR_PATH = Path(__file__).resolve().parent / "avatar.jpg"

# Exact normalized coordinates of the 4-pointed star glints inside her eyes (measured on 1024x1024)
LEFT_EYE_STAR_UV = (0.4235, 0.5939)
RIGHT_EYE_STAR_UV = (0.6136, 0.5660)

_RGBA_CACHE: dict[int, Image.Image] = {}
_DATA_URI_CACHE: dict[int, str] = {}


def get_avatar_rgba(target_size: int = 360) -> Image.Image:
    """Load avatar.jpg, flood-fill remove outer black background, smooth edges, and return RGBA PIL Image."""
    if target_size in _RGBA_CACHE:
        return _RGBA_CACHE[target_size].copy()

    img = Image.open(AVATAR_PATH).convert("RGB")
    arr = np.array(img)
    gray = arr.mean(axis=2)
    h, w = gray.shape

    bg = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if gray[y, x] <= 10 and not bg[y, x]:
                bg[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if gray[y, x] <= 10 and not bg[y, x]:
                bg[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not bg[ny, nx] and gray[ny, nx] <= 10:
                bg[ny, nx] = True
                q.append((ny, nx))

    fg_mask = (~bg).astype(np.uint8) * 255
    mask_img = Image.fromarray(fg_mask, mode="L")
    blurred = mask_img.filter(ImageFilter.GaussianBlur(radius=0.8))
    alpha_arr = np.array(blurred, dtype=np.float32)
    alpha_arr = np.where(bg & (alpha_arr < 40), 0.0, alpha_arr)
    alpha_u8 = np.clip(alpha_arr, 0, 255).astype(np.uint8)

    rgba = np.dstack([arr, alpha_u8])
    out = Image.fromarray(rgba, mode="RGBA").resize((target_size, target_size), Image.Resampling.LANCZOS)
    _RGBA_CACHE[target_size] = out
    return out.copy()


def get_avatar_data_uri(target_size: int = 360) -> str:
    """Return a compact quantized transparent PNG data URI."""
    if target_size in _DATA_URI_CACHE:
        return _DATA_URI_CACHE[target_size]
    out = get_avatar_rgba(target_size)
    quantized = out.quantize(colors=96, method=Image.Quantize.FASTOCTREE)
    buf = io.BytesIO()
    quantized.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    uri = f"data:image/png;base64,{b64}"
    _DATA_URI_CACHE[target_size] = uri
    return uri
