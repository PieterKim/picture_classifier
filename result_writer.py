"""Write photo organizing results to summary files."""

import csv
from dataclasses import dataclass
from pathlib import Path

from file_organizer import FailedFile, OrganizedFile


@dataclass(frozen=True)
class SummaryPaths:
    """Paths of generated result summary files."""

    csv_path: Path
    log_path: Path


def write_result_files(
    output_folder: Path,
    organized_files: list[OrganizedFile],
    failed_files: list[FailedFile],
    dry_run: bool,
) -> SummaryPaths:
    """Write summary.csv and log.txt into the output folder."""
    output_folder.mkdir(parents=True, exist_ok=True)
    csv_path = output_folder / "summary.csv"
    log_path = output_folder / "log.txt"

    write_summary_csv(csv_path, organized_files, failed_files, dry_run)
    write_log_txt(log_path, organized_files, failed_files, dry_run)

    return SummaryPaths(csv_path=csv_path, log_path=log_path)


def write_summary_csv(
    csv_path: Path,
    organized_files: list[OrganizedFile],
    failed_files: list[FailedFile],
    dry_run: bool,
) -> None:
    """Write machine-readable processing results."""
    with csv_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "status",
                "source_path",
                "destination_path",
                "category",
                "feature",
                "confidence",
                "date_source",
                "reason",
            ],
        )
        writer.writeheader()

        status = "dry_run" if dry_run else "organized"
        for organized_file in organized_files:
            writer.writerow(
                {
                    "status": status,
                    "source_path": str(organized_file.source_path),
                    "destination_path": str(organized_file.destination_path),
                    "category": organized_file.category,
                    "feature": organized_file.feature,
                    "confidence": f"{organized_file.confidence:.2f}",
                    "date_source": organized_file.date_source,
                    "reason": "",
                }
            )

        for failed_file in failed_files:
            writer.writerow(
                {
                    "status": "failed",
                    "source_path": str(failed_file.source_path),
                    "destination_path": "",
                    "category": "",
                    "feature": "",
                    "confidence": "",
                    "date_source": "",
                    "reason": failed_file.reason,
                }
            )


def write_log_txt(
    log_path: Path,
    organized_files: list[OrganizedFile],
    failed_files: list[FailedFile],
    dry_run: bool,
) -> None:
    """Write human-readable processing results."""
    lines = [
        "Photo organizer result",
        f"Mode: {'dry-run' if dry_run else 'copy'}",
        f"Organized: {len(organized_files)}",
        f"Failed: {len(failed_files)}",
        "",
        "Organized files:",
    ]

    for organized_file in organized_files:
        lines.append(
            f"- {organized_file.source_path} -> {organized_file.destination_path} "
            f"| category={organized_file.category} "
            f"| feature={organized_file.feature} "
            f"| confidence={organized_file.confidence:.2f}"
        )

    lines.append("")
    lines.append("Failed files:")
    for failed_file in failed_files:
        lines.append(f"- {failed_file.source_path} | reason={failed_file.reason}")

    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
