"""Image validation, in-memory resizing, and Cloudflare Workers AI Vision client."""

from __future__ import annotations

import io
import json
import re
from typing import Any

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field, ValidationError

from app.settings import settings

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_SOURCE_PIXELS = 25_000_000
MAX_RESIZED_DIMENSION = 1280
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}

VISION_PROMPT = """You are assisting a school tutor by carefully describing an educational image uploaded by a student (such as handwritten work, a textbook diagram, a science observation, or a math problem screenshot).
Do not guess or invent unreadable handwriting. If anything is blurry, cropped, or unclear, state that uncertainty explicitly.
Do not focus on or extract personal identity details.

Return ONLY a valid JSON object with exactly these keys:
- "image_description": concise description of what is shown in the image
- "visible_text": readable text, equations, or labels from the image (empty string if none or unreadable)
- "detected_subject": likely school subject such as "Mathematics", "Science", "Geography", "Language", or "General"
- "possible_topic": specific topic or skill shown
- "observations": array of short factual observations (for example, steps visible in student work or diagram parts)
- "uncertainty": description of anything unclear, ambiguous, or hard to read (empty string if everything is clear)
"""


class ImageValidationError(Exception):
    def __init__(self, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class CloudflareVisionError(Exception):
    pass


class VisionAnalysis(BaseModel):
    image_description: str = ""
    visible_text: str = ""
    detected_subject: str = "General"
    possible_topic: str = ""
    observations: list[str] = Field(default_factory=list)
    uncertainty: str = ""


def prepare_image_bytes(
    raw_bytes: bytes,
    declared_content_type: str | None = None,
) -> tuple[bytes, dict[str, Any]]:
    """Validate an uploaded image in memory, strip metadata, and resize if oversized."""
    if not raw_bytes:
        raise ImageValidationError("Uploaded image file is empty.", status_code=400)
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise ImageValidationError(
            "Image exceeds the maximum allowed size of 5 MB.",
            status_code=413,
        )

    if declared_content_type:
        normalized_ct = declared_content_type.split(";")[0].strip().lower()
        if normalized_ct and normalized_ct != "application/octet-stream" and normalized_ct not in ALLOWED_CONTENT_TYPES:
            raise ImageValidationError(
                "Unsupported image format. Please upload a JPEG, PNG, or WebP image.",
                status_code=415,
            )

    previous_limit = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = MAX_SOURCE_PIXELS
    try:
        with Image.open(io.BytesIO(raw_bytes)) as probe:
            image_format = (probe.format or "").upper()
            width, height = probe.size
            probe.verify()
    except Image.DecompressionBombError as exc:
        raise ImageValidationError(
            "Image dimensions are too large to process safely.",
            status_code=413,
        ) from exc
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(
            "Invalid or corrupted image file. Please upload a valid JPEG, PNG, or WebP image.",
            status_code=400,
        ) from exc
    finally:
        Image.MAX_IMAGE_PIXELS = previous_limit

    if image_format not in ALLOWED_IMAGE_FORMATS:
        raise ImageValidationError(
            "Unsupported image format. Please upload a JPEG, PNG, or WebP image.",
            status_code=415,
        )

    if width <= 0 or height <= 0 or width * height > MAX_SOURCE_PIXELS:
        raise ImageValidationError(
            "Image dimensions are outside supported limits.",
            status_code=413,
        )

    with Image.open(io.BytesIO(raw_bytes)) as img:
        img = ImageOps.exif_transpose(img)
        resized = False
        if max(img.size) > MAX_RESIZED_DIMENSION:
            img.thumbnail((MAX_RESIZED_DIMENSION, MAX_RESIZED_DIMENSION), Image.Resampling.LANCZOS)
            resized = True

        # Strip EXIF/metadata by writing clean pixel data to an in-memory buffer.
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        output = io.BytesIO()
        target_format = "PNG" if image_format == "PNG" else "JPEG"
        save_kwargs: dict[str, Any] = {"optimize": True}
        if target_format == "JPEG":
            save_kwargs["quality"] = 85
        img.save(output, format=target_format, **save_kwargs)
        processed = output.getvalue()
        final_width, final_height = img.size

    metadata = {
        "original_format": image_format,
        "processed_format": target_format,
        "original_width": width,
        "original_height": height,
        "processed_width": final_width,
        "processed_height": final_height,
        "resized": resized,
        "processed_bytes": len(processed),
    }
    return processed, metadata


def _parse_vision_response(raw_text: str) -> VisionAnalysis:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip(), flags=re.IGNORECASE)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return VisionAnalysis.model_validate(parsed)
    except (json.JSONDecodeError, ValidationError):
        pass

    return VisionAnalysis(
        image_description=raw_text.strip() or "An educational image was uploaded.",
        visible_text="",
        detected_subject="General",
        possible_topic="",
        observations=[],
        uncertainty="The vision output was unstructured; some image details may need clarification.",
    )


class CloudflareVisionService:
    base_url = "https://api.cloudflare.com/client/v4/accounts"

    async def analyze_image(
        self,
        image_bytes: bytes,
        student_question: str = "",
    ) -> VisionAnalysis:
        account_id = settings.cloudflare_account_id
        api_token = settings.cloudflare_api_token
        model_id = settings.cloudflare_vision_model

        if not account_id or not api_token:
            raise CloudflareVisionError("Cloudflare Vision credentials are not configured")

        endpoint = f"{self.base_url}/{account_id}/ai/run/{model_id}"
        prompt = VISION_PROMPT
        if student_question.strip():
            prompt += f"\nStudent's question or note about this image: {student_question.strip()}"

        # Matches Cloudflare Workers AI sync-input.json schema for @cf/meta/llama-3.2-11b-vision-instruct:
        # prompt (string) + image (array of 8-bit unsigned integers 0..255).
        payload = {
            "prompt": prompt,
            "image": list(image_bytes),
            "max_tokens": 700,
            "temperature": 0.2,
        }

        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                response = await client.post(
                    endpoint,
                    headers={
                        "Authorization": f"Bearer {api_token}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise CloudflareVisionError("Cloudflare Vision request timed out") from exc
        except httpx.HTTPError as exc:
            raise CloudflareVisionError("Unable to reach Cloudflare Vision") from exc

        if response.status_code == 429:
            raise CloudflareVisionError("Cloudflare Vision rate limit reached")
        if response.status_code >= 400:
            detail_msg = ""
            try:
                err_body = response.json()
                errors = err_body.get("errors") or []
                if errors and isinstance(errors[0], dict):
                    detail_msg = str(errors[0].get("message", ""))
            except ValueError:
                detail_msg = ""
            if "agree" in detail_msg.lower() or "license" in detail_msg.lower():
                raise CloudflareVisionError(
                    "Cloudflare Vision model license acceptance is required; run the one-time setup request documented in README.md."
                )
            raise CloudflareVisionError(
                f"Cloudflare Vision provider error ({response.status_code})"
            )

        try:
            body = response.json()
        except ValueError as exc:
            raise CloudflareVisionError("Cloudflare Vision returned invalid JSON") from exc

        if body.get("success") is False:
            raise CloudflareVisionError("Cloudflare Vision reported an unsuccessful request")

        result = body.get("result") if isinstance(body, dict) else None
        raw_text: str | None = None
        if isinstance(result, dict) and isinstance(result.get("response"), str):
            raw_text = result["response"]
        elif isinstance(body, dict) and isinstance(body.get("response"), str):
            raw_text = body["response"]

        if not raw_text:
            raise CloudflareVisionError("Cloudflare Vision returned an empty response")

        return _parse_vision_response(raw_text)
