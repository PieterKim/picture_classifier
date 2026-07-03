"""Find image files in a folder."""

from pathlib import Path


SUPPORTED_IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
    ".gif",
}


def is_supported_image(file_path: Path) -> bool:
    """Return True when the file has a supported image extension."""
    return file_path.is_file() and file_path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS


def find_image_files(folder_path: Path, recursive: bool = False) -> list[Path]:
    """Return supported image files inside the given folder."""
    paths = folder_path.rglob("*") if recursive else folder_path.iterdir()
    return sorted(file_path for file_path in paths if is_supported_image(file_path))
