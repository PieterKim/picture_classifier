"""Photo organizer CLI entry point."""

import argparse
import json
from pathlib import Path

from app_config import AppConfig, load_app_config
from date_reader import get_photo_date
from file_organizer import (
    FailedFile,
    OrganizedFile,
    copy_photo,
    get_available_classified_destination_path,
    get_default_output_folder,
)
from image_classifier import ClassificationError, ClassificationResult, classify_image
from photo_scanner import SUPPORTED_IMAGE_EXTENSIONS, find_image_files
from result_writer import write_result_files


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Classify photos with OpenAI and organize them by category.",
    )
    parser.add_argument(
        "source_folder",
        help="Folder path that contains photos to organize.",
    )
    parser.add_argument(
        "--output",
        help="Folder path where organized photos and summary files will be saved.",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Search image files in child folders too.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show classification and destination paths without copying photos.",
    )
    parser.add_argument(
        "--config",
        default="config.json",
        help="JSON config file path for categories and fallback settings.",
    )
    return parser.parse_args()


def validate_source_folder(folder_path: Path) -> tuple[bool, str]:
    """Validate that the input path exists and is a folder."""
    if not folder_path.exists():
        return False, f"Input folder does not exist: {folder_path}"

    if not folder_path.is_dir():
        return False, f"Input path is not a folder: {folder_path}"

    return True, ""


def main() -> int:
    """Run the photo organizing flow."""
    args = parse_args()
    source_folder = Path(args.source_folder).expanduser()

    is_valid, error_message = validate_source_folder(source_folder)
    if not is_valid:
        print(error_message)
        return 1

    try:
        app_config = load_app_config(Path(args.config).expanduser())
    except (OSError, json.JSONDecodeError) as error:
        print(f"Config file could not be loaded: {error}")
        return 1

    output_folder = (
        Path(args.output).expanduser()
        if args.output
        else get_default_output_folder(source_folder)
    )
    image_files = find_image_files(source_folder, recursive=args.recursive)
    image_files = exclude_output_folder_files(image_files, output_folder)
    supported_extensions = ", ".join(sorted(SUPPORTED_IMAGE_EXTENSIONS))

    print("Photo organizer started.")
    print(f"Source folder: {source_folder}")
    print(f"Output folder: {output_folder}")
    print(f"Recursive: {args.recursive}")
    print(f"Dry run: {args.dry_run}")
    print(f"Categories: {', '.join(app_config.categories)}")
    print(f"Supported extensions: {supported_extensions}")
    print(f"Total image files: {len(image_files)}")

    if not image_files:
        print("No image files found in the source folder.")
        return 0

    organized_files: list[OrganizedFile] = []
    failed_files: list[FailedFile] = []
    reserved_paths: set[Path] = set()

    total_files = len(image_files)
    for index, image_file in enumerate(image_files, start=1):
        print(f"[{index}/{total_files}] Processing: {image_file}")
        try:
            photo_date = get_photo_date(image_file)
            print(
                f"  Date: {photo_date.value.strftime('%Y-%m-%d %H:%M:%S')} "
                f"({photo_date.source})"
            )
            classification = classify_with_fallback(image_file, app_config)
            print(
                f"  Classification: category={classification.category}, "
                f"feature={classification.feature}, "
                f"confidence={classification.confidence:.2f}"
            )
            destination_path = get_available_classified_destination_path(
                output_folder=output_folder,
                category=classification.category,
                photo_date=photo_date.value,
                feature=classification.feature,
                extension=image_file.suffix,
                fallback_category=app_config.fallback_category,
                fallback_feature=app_config.fallback_feature,
                reserved_paths=reserved_paths,
            )
            reserved_paths.add(destination_path)

            if args.dry_run:
                print(f"  [DRY-RUN] Would copy to: {destination_path}")
            else:
                copy_photo(image_file, destination_path)
                print(f"  Copied to: {destination_path}")

            organized_files.append(
                OrganizedFile(
                    source_path=image_file,
                    destination_path=destination_path,
                    date_source=photo_date.source,
                    category=classification.category,
                    feature=classification.feature,
                    confidence=classification.confidence,
                )
            )
        except OSError as error:
            failed_files.append(FailedFile(source_path=image_file, reason=str(error)))
            print(f"  Failed: {error}")

    print_results(output_folder, organized_files, failed_files, dry_run=args.dry_run)
    summary_paths = write_result_files(
        output_folder=output_folder,
        organized_files=organized_files,
        failed_files=failed_files,
        dry_run=args.dry_run,
    )
    print()
    print(f"Summary CSV: {summary_paths.csv_path}")
    print(f"Log TXT: {summary_paths.log_path}")

    return 0


def classify_with_fallback(image_file: Path, app_config: AppConfig) -> ClassificationResult:
    """Classify an image, falling back to config values when OpenAI fails."""
    try:
        return classify_image(
            image_path=image_file,
            categories=app_config.categories,
            fallback_category=app_config.fallback_category,
            fallback_feature=app_config.fallback_feature,
            confidence_threshold=app_config.confidence_threshold,
        )
    except ClassificationError as error:
        print(f"Classification warning: {image_file.name} - {error}")
        return ClassificationResult(
            category=app_config.fallback_category,
            feature=app_config.fallback_feature,
            confidence=0.0,
            reason=str(error),
        )


def exclude_output_folder_files(image_files: list[Path], output_folder: Path) -> list[Path]:
    """Avoid re-processing files already inside the output folder."""
    output_root = output_folder.resolve()
    filtered_files = []
    for image_file in image_files:
        try:
            image_file.resolve().relative_to(output_root)
        except ValueError:
            filtered_files.append(image_file)
    return filtered_files


def print_results(
    output_folder: Path,
    organized_files: list[OrganizedFile],
    failed_files: list[FailedFile],
    dry_run: bool,
) -> None:
    """Print processing results to CLI."""
    print()
    print("Summary:")
    print(f"Mode: {'dry-run' if dry_run else 'copy'}")
    print(f"Organized: {len(organized_files)}")
    print(f"Failed: {len(failed_files)}")

    if organized_files:
        print()
        print("Planned files:" if dry_run else "Organized files:")
        for organized_file in organized_files:
            relative_destination = organized_file.destination_path.relative_to(output_folder)
            print(
                f"- {organized_file.source_path.name} -> "
                f"{relative_destination} | category: {organized_file.category} "
                f"| feature: {organized_file.feature} "
                f"| confidence: {organized_file.confidence:.2f} "
                f"| date source: {organized_file.date_source}"
            )

    if failed_files:
        print()
        print("Failed files:")
        for failed_file in failed_files:
            print(f"- {failed_file.source_path.name} | reason: {failed_file.reason}")


if __name__ == "__main__":
    raise SystemExit(main())
