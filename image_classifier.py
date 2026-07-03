"""Classify images into user-defined categories with OpenAI."""

import base64
import json
import mimetypes
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ClassificationError(Exception):
    """Raised when image classification cannot be completed."""


@dataclass(frozen=True)
class ClassificationResult:
    """Result returned by the image classification agent."""

    category: str
    feature: str
    confidence: float
    reason: str


def classify_image(
    image_path: Path,
    categories: tuple[str, ...],
    fallback_category: str,
    fallback_feature: str,
    confidence_threshold: float,
) -> ClassificationResult:
    """Classify one image with OpenAI and normalize the response."""
    if os.getenv("PHOTO_ORGANIZER_DISABLE_OPENAI") == "1":
        raise ClassificationError("OpenAI classification is disabled.")

    load_env_file()
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL")

    if not api_key:
        raise ClassificationError("OPENAI_API_KEY is not set.")

    if not model:
        raise ClassificationError("OPENAI_MODEL is not set.")

    data_url = encode_image_as_data_url(image_path)
    raw_result = request_image_classification(
        image_data_url=data_url,
        model=model,
        categories=categories,
        fallback_category=fallback_category,
    )
    return normalize_classification(
        raw_result=raw_result,
        categories=categories,
        fallback_category=fallback_category,
        fallback_feature=fallback_feature,
        confidence_threshold=confidence_threshold,
    )


def load_env_file() -> None:
    """Load .env when python-dotenv is installed."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return

    load_dotenv()


def encode_image_as_data_url(image_path: Path) -> str:
    """Encode a local image as a Base64 data URL."""
    mime_type, _ = mimetypes.guess_type(image_path.name)
    if mime_type is None:
        mime_type = "image/jpeg"

    encoded_image = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded_image}"


def request_image_classification(
    image_data_url: str,
    model: str,
    categories: tuple[str, ...],
    fallback_category: str,
) -> dict[str, Any]:
    """Send the image to OpenAI and return parsed JSON."""
    try:
        from openai import OpenAI
    except ImportError as error:
        raise ClassificationError(
            "openai package is not installed. Run: python -m pip install -r requirements.txt"
        ) from error

    prompt = build_classification_prompt(categories, fallback_category)
    client = OpenAI()
    response = client.responses.create(
        model=model,
        input=[
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": prompt},
                    {"type": "input_image", "image_url": image_data_url},
                ],
            }
        ],
    )

    try:
        return json.loads(response.output_text)
    except (AttributeError, json.JSONDecodeError) as error:
        raise ClassificationError("OpenAI response was not valid JSON.") from error


def build_classification_prompt(categories: tuple[str, ...], fallback_category: str) -> str:
    """Build a strict JSON classification prompt."""
    category_text = ", ".join(categories)
    return (
        "Analyze the image and choose the closest category.\n"
        f"Allowed categories: {category_text}, {fallback_category}\n\n"
        "Rules:\n"
        f"- Use {fallback_category} if the image is not similar enough to any category.\n"
        "- feature must be a short Korean noun suitable for a file name.\n"
        "- Good feature examples: 골프, 파스타, 시드니, 영수증, 발표.\n"
        "- Return JSON only. Do not include markdown or explanations outside JSON.\n\n"
        "JSON format:\n"
        '{"category":"음식","feature":"파스타","confidence":0.86,"reason":"음식 사진으로 보임"}'
    )


def normalize_classification(
    raw_result: dict[str, Any],
    categories: tuple[str, ...],
    fallback_category: str,
    fallback_feature: str,
    confidence_threshold: float,
) -> ClassificationResult:
    """Normalize model output and apply fallback rules."""
    allowed_categories = set(categories) | {fallback_category}
    category = str(raw_result.get("category", fallback_category)).strip()
    feature = str(raw_result.get("feature", fallback_feature)).strip()
    reason = str(raw_result.get("reason", "")).strip()

    try:
        confidence = float(raw_result.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0

    if category not in allowed_categories or confidence < confidence_threshold:
        category = fallback_category

    if not feature:
        feature = fallback_feature

    return ClassificationResult(
        category=category,
        feature=feature,
        confidence=confidence,
        reason=reason,
    )
