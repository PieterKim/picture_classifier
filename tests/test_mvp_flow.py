"""Tests for the photo organizing flow."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from app_config import parse_app_config
from date_reader import get_photo_date
from file_organizer import create_classified_file_name
from image_classifier import normalize_classification
from photo_scanner import find_image_files


TRAVEL = "\uc5ec\ud589"
FOOD = "\uc74c\uc2dd"
ETC = "\uae30\ud0c0"
UNCLASSIFIED = "\ubbf8\ubd84\ub958"
PASTA = "\ud30c\uc2a4\ud0c0"


class PhotoOrganizingFlowTest(unittest.TestCase):
    def test_find_image_files_filters_supported_extensions(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            (folder / "a.jpg").touch()
            (folder / "b.PNG").touch()
            (folder / "note.txt").touch()

            image_names = [path.name for path in find_image_files(folder)]

            self.assertEqual(image_names, ["a.jpg", "b.PNG"])

    def test_recursive_option_finds_images_in_child_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            child_folder = folder / "child"
            child_folder.mkdir()
            (child_folder / "a.jpg").touch()

            non_recursive = find_image_files(folder, recursive=False)
            recursive = find_image_files(folder, recursive=True)

            self.assertEqual(non_recursive, [])
            self.assertEqual([path.name for path in recursive], ["a.jpg"])

    def test_get_photo_date_uses_exif_first(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            image_path = Path(temp_dir) / "exif.jpg"
            image = Image.new("RGB", (1, 1), (255, 255, 255))
            exif = Image.Exif()
            exif[36867] = "2024:01:15 13:20:30"
            image.save(image_path, exif=exif)

            photo_date = get_photo_date(image_path)

            self.assertEqual(photo_date.source, "exif")
            self.assertEqual(photo_date.value.strftime("%Y-%m-%d"), "2024-01-15")

    def test_create_classified_file_name_uses_date_feature_and_extension(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            image_path = Path(temp_dir) / "sample.PNG"
            Image.new("RGB", (1, 1), (0, 0, 0)).save(image_path)
            photo_date = get_photo_date(image_path)

            file_name = create_classified_file_name(
                photo_date=photo_date.value,
                feature=PASTA,
                extension=image_path.suffix,
                fallback_feature=UNCLASSIFIED,
            )

            self.assertRegex(file_name, rf"^\d{{4}}-\d{{2}}-\d{{2}}-{PASTA}\.png$")

    def test_low_confidence_classification_uses_fallback_category(self) -> None:
        result = normalize_classification(
            raw_result={
                "category": FOOD,
                "feature": PASTA,
                "confidence": 0.2,
                "reason": "low confidence",
            },
            categories=(TRAVEL, FOOD),
            fallback_category=ETC,
            fallback_feature=UNCLASSIFIED,
            confidence_threshold=0.55,
        )

        self.assertEqual(result.category, ETC)
        self.assertEqual(result.feature, PASTA)

    def test_config_file_can_customize_categories(self) -> None:
        config = parse_app_config(
            {
                "categories": ["A", "B"],
                "fallback_category": "Z",
                "fallback_feature": "unknown",
                "confidence_threshold": 0.7,
            }
        )

        self.assertEqual(config.categories, ("A", "B"))
        self.assertEqual(config.fallback_category, "Z")
        self.assertEqual(config.fallback_feature, "unknown")
        self.assertEqual(config.confidence_threshold, 0.7)

    def test_main_copies_to_custom_output_and_writes_summary(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir) / "source"
            output_folder = Path(temp_dir) / "result"
            folder.mkdir()
            source_image = folder / "sample.jpg"
            Image.new("RGB", (1, 1), (0, 0, 0)).save(source_image)
            env = build_no_openai_env()

            result = subprocess.run(
                [
                    sys.executable,
                    "main.py",
                    str(folder),
                    "--output",
                    str(output_folder),
                ],
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )

            copied_files = list((output_folder / ETC).rglob("*.jpg"))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(len(copied_files), 1)
            self.assertTrue((output_folder / "summary.csv").exists())
            self.assertTrue((output_folder / "log.txt").exists())
            self.assertTrue(source_image.exists())
            self.assertIn("Organized: 1", result.stdout)

    def test_dry_run_does_not_copy_images_but_writes_summary(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir) / "source"
            child_folder = folder / "child"
            output_folder = Path(temp_dir) / "result"
            child_folder.mkdir(parents=True)
            source_image = child_folder / "sample.jpg"
            Image.new("RGB", (1, 1), (0, 0, 0)).save(source_image)
            env = build_no_openai_env()

            result = subprocess.run(
                [
                    sys.executable,
                    "main.py",
                    str(folder),
                    "--output",
                    str(output_folder),
                    "--recursive",
                    "--dry-run",
                ],
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )

            copied_files = list(output_folder.rglob("*.jpg"))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(copied_files, [])
            self.assertTrue((output_folder / "summary.csv").exists())
            self.assertTrue((output_folder / "log.txt").exists())
            self.assertIn("[1/1] Processing:", result.stdout)
            self.assertIn("[DRY-RUN] Would copy to:", result.stdout)
            self.assertIn("Mode: dry-run", result.stdout)
            self.assertIn("Planned files:", result.stdout)


def build_no_openai_env() -> dict[str, str]:
    """Return an environment that prevents real OpenAI calls in tests."""
    env = os.environ.copy()
    env.pop("OPENAI_API_KEY", None)
    env.pop("OPENAI_MODEL", None)
    env["PHOTO_ORGANIZER_DISABLE_OPENAI"] = "1"
    return env


if __name__ == "__main__":
    unittest.main()
