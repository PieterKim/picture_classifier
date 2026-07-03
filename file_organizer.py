"""Create categorized file names, folders, and copied photo files."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from shutil import copy2


OUTPUT_FOLDER_NAME = "organized_photos"
WINDOWS_INVALID_FILENAME_CHARS = '<>:"/\\|?*'


@dataclass(frozen=True)
class OrganizedFile:
    """Information about one successfully organized file."""

    source_path: Path
    destination_path: Path
    date_source: str
    category: str
    feature: str
    confidence: float


@dataclass(frozen=True)
class FailedFile:
    """Information about one file that could not be organized."""

    source_path: Path
    reason: str


def get_default_output_folder(source_folder: Path) -> Path:
    """Return the default folder where organized photos are copied."""
    return source_folder / OUTPUT_FOLDER_NAME


def get_category_folder(output_folder: Path, category: str, fallback_category: str) -> Path:
    """Return the folder for a classification category."""
    return output_folder / sanitize_path_part(category, fallback=fallback_category)


def create_classified_file_name(
    photo_date: datetime,
    feature: str,
    extension: str,
    fallback_feature: str = "미분류",
    duplicate_number: int | None = None,
) -> str:
    """Create a file name like 2025-07-11-golf.jpg."""
    date_text = photo_date.strftime("%Y-%m-%d")
    safe_feature = sanitize_path_part(feature, fallback=fallback_feature)
    normalized_extension = extension.lower()

    if duplicate_number is None:
        return f"{date_text}-{safe_feature}{normalized_extension}"

    return f"{date_text}-{safe_feature}_{duplicate_number:03d}{normalized_extension}"


def get_available_classified_destination_path(
    output_folder: Path,
    category: str,
    photo_date: datetime,
    feature: str,
    extension: str,
    fallback_category: str,
    fallback_feature: str,
    reserved_paths: set[Path] | None = None,
) -> Path:
    """Return a categorized destination path without overwriting files."""
    reserved_paths = reserved_paths or set()
    category_folder = get_category_folder(output_folder, category, fallback_category)
    first_path = category_folder / create_classified_file_name(
        photo_date=photo_date,
        feature=feature,
        extension=extension,
        fallback_feature=fallback_feature,
    )

    if not first_path.exists() and first_path not in reserved_paths:
        return first_path

    duplicate_number = 2
    while True:
        destination_path = category_folder / create_classified_file_name(
            photo_date=photo_date,
            feature=feature,
            extension=extension,
            fallback_feature=fallback_feature,
            duplicate_number=duplicate_number,
        )
        if not destination_path.exists() and destination_path not in reserved_paths:
            return destination_path
        duplicate_number += 1


def sanitize_path_part(value: str, fallback: str) -> str:
    """Return text that is safe to use as a Windows file or folder name."""
    cleaned_chars = []
    for char in value.strip():
        if char in WINDOWS_INVALID_FILENAME_CHARS or ord(char) < 32:
            continue
        cleaned_chars.append(char)

    cleaned = "".join(cleaned_chars).strip().strip(".")
    cleaned = "_".join(cleaned.split())
    return cleaned or fallback


def copy_photo(source_path: Path, destination_path: Path) -> None:
    """Create the destination folder and copy one photo."""
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    copy2(source_path, destination_path)
