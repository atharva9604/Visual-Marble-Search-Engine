from __future__ import annotations

from io import BytesIO

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024


async def read_upload_as_image(upload: UploadFile) -> Image.Image:
    if not upload.filename:
        raise HTTPException(status_code=400, detail="Please choose an image to search.")
    extension = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
    if extension not in {"jpg", "jpeg", "png", "webp"} or (
        upload.content_type and upload.content_type not in ALLOWED_CONTENT_TYPES
    ):
        raise HTTPException(status_code=415, detail="Use a JPG, JPEG, PNG, or WEBP image.")
    payload = await upload.read(MAX_UPLOAD_BYTES + 1)
    if not payload:
        raise HTTPException(status_code=400, detail="The uploaded image is empty.")
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image is too large. The limit is 20 MB.")
    try:
        with Image.open(BytesIO(payload)) as opened:
            opened.verify()
        with Image.open(BytesIO(payload)) as opened:
            return ImageOps.exif_transpose(opened).convert("RGB").copy()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="That file is not a valid image.") from exc
