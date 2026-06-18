"""Image processor — random slight color variations via Pillow."""

import logging
import random
from pathlib import Path

from PIL import Image, ImageEnhance

logger = logging.getLogger(__name__)


def process_image(
    input_path: Path,
    output_dir: Path,
    brightness_variance: float = 0.15,
    contrast_variance: float = 0.15,
    saturation_variance: float = 0.15,
    hue_variance: float = 0.05,
    seed: int | None = None,
) -> Path:
    """Apply random slight color variations to an image.

    Returns the path to the processed output file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    img = Image.open(input_path).convert("RGB")
    file_size = input_path.stat().st_size
    rng = random.Random(seed if seed is not None else file_size)

    # Brightness: 1.0 = original, <1 darker, >1 brighter
    b_factor = 1.0 + rng.uniform(-brightness_variance, brightness_variance)
    b_factor = max(0.5, min(1.5, b_factor))
    img = ImageEnhance.Brightness(img).enhance(b_factor)

    # Contrast
    c_factor = 1.0 + rng.uniform(-contrast_variance, contrast_variance)
    c_factor = max(0.5, min(1.5, c_factor))
    img = ImageEnhance.Contrast(img).enhance(c_factor)

    # Saturation
    s_factor = 1.0 + rng.uniform(-saturation_variance, saturation_variance)
    s_factor = max(0.5, min(1.5, s_factor))
    img = ImageEnhance.Color(img).enhance(s_factor)

    # Hue shift (via HSV)
    h_shift_deg = rng.uniform(-hue_variance * 180, hue_variance * 180)
    if abs(h_shift_deg) > 0.1:
        h_shift = int(h_shift_deg / 360 * 255)
        img_hsv = img.convert("HSV")
        h, s, v = img_hsv.split()
        h = h.point(lambda x: (x + h_shift) % 256)
        img = Image.merge("HSV", (h, s, v)).convert("RGB")

    output_path = output_dir / f"processed_{input_path.stem}.jpg"
    img.save(output_path, "JPEG", quality=92)
    logger.info("Processed image: %s", output_path)
    return output_path
