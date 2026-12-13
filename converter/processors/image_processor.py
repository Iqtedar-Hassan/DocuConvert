from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps


MAX_IMAGE_DIMENSION = 10_000
MAX_IMAGE_PIXELS = 50_000_000


def _validated_image(source: Path) -> Image.Image:
    opened = Image.open(source)
    image = None
    try:
        image = ImageOps.exif_transpose(opened)
        image.load()
        if image.width > MAX_IMAGE_DIMENSION or image.height > MAX_IMAGE_DIMENSION:
            raise ValueError("The image dimensions exceed the allowed limit.")
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise ValueError("The image pixel count exceeds the allowed limit.")
        if getattr(image, "n_frames", 1) != 1:
            raise ValueError("Animated or multi-frame images are not supported.")
        return image.copy()
    finally:
        if image is not None and image is not opened:
            image.close()
        opened.close()


def image_to_pdf(source: Path, destination: Path) -> tuple[str, str]:
    with _validated_image(source) as image:
        converted = image.convert("RGB")
        output = destination / "converted-image.pdf"
        converted.save(output, "PDF", resolution=150.0)
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("The PDF output was not generated.")
    return str(output), "application/pdf"


def image_to_image(source: Path, destination: Path, target: str) -> tuple[str, str]:
    with _validated_image(source) as image:
        output = destination / f"converted-image.{target}"
        if target == "jpg":
            image.convert("RGB").save(output, "JPEG", quality=92, optimize=True)
            mime = "image/jpeg"
        else:
            image.convert("RGBA").save(output, "PNG", optimize=True)
            mime = "image/png"
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("The image output was not generated.")
    return str(output), mime
