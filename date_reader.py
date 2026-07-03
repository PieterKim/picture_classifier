"""Read the date that should be used to organize a photo."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PIL import Image, UnidentifiedImageError


EXIF_DATETIME_ORIGINAL = 36867
EXIF_DATETIME_DIGITIZED = 36868
EXIF_DATETIME = 306


@dataclass(frozen=True)
class PhotoDate:
    """Date information found for a photo."""

    value: datetime
    source: str


def get_photo_date(file_path: Path) -> PhotoDate:
    """Return EXIF shooting date first, then file modified date."""
    exif_date = read_exif_date(file_path)
    if exif_date is not None:
        return PhotoDate(value=exif_date, source="exif")

    modified_date = datetime.fromtimestamp(file_path.stat().st_mtime)
    return PhotoDate(value=modified_date, source="file_modified")


def read_exif_date(file_path: Path) -> datetime | None:
    """Return a photo date from EXIF metadata when it exists."""
    try:
        with Image.open(file_path) as image:
            exif = image.getexif()
    except (OSError, UnidentifiedImageError):
        return None

    for tag_id in (EXIF_DATETIME_ORIGINAL, EXIF_DATETIME_DIGITIZED, EXIF_DATETIME):
        raw_value = exif.get(tag_id)
        parsed_date = parse_exif_datetime(raw_value)
        if parsed_date is not None:
            return parsed_date

    return None


def parse_exif_datetime(raw_value: object) -> datetime | None:
    """Parse EXIF datetime text like '2024:01:15 13:20:30'."""
    if not isinstance(raw_value, str):
        return None

    try:
        return datetime.strptime(raw_value, "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None
