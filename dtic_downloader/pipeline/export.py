"""Export thesis metadata to CSV, JSON, and BibTeX."""

import csv
import json
import logging
from pathlib import Path
from typing import Optional

from dtic_downloader.pipeline.citations import generate_bibtex_file, to_apa7, to_chicago

logger = logging.getLogger(__name__)

CSV_FIELDS = [
    "accession_number",
    "title",
    "authors",
    "corporate_author",
    "date_published",
    "degree_type",
    "descriptors",
    "report_number",
    "pages",
    "pdf_url",
    "citation_url",
    "downloaded",
    "download_path",
    "abstract",
]


def export_csv(theses: list, output_path: str, fields: Optional[list[str]] = None):
    """Export theses to CSV."""
    fields = fields or CSV_FIELDS
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for thesis in theses:
            row = {
                "accession_number": thesis.accession_number,
                "title": thesis.title,
                "authors": "; ".join(thesis.authors),
                "corporate_author": thesis.corporate_author,
                "date_published": thesis.date_published or "",
                "degree_type": thesis.degree_type,
                "descriptors": "; ".join(thesis.descriptors),
                "report_number": thesis.report_number,
                "pages": thesis.pages or "",
                "pdf_url": thesis.pdf_url,
                "citation_url": thesis.citation_url,
                "downloaded": thesis.downloaded,
                "download_path": thesis.download_path,
                "abstract": thesis.abstract,
            }
            writer.writerow(row)
    logger.info("Exported %d theses to CSV: %s", len(theses), output_path)


def export_json(theses: list, output_path: str):
    """Export theses to JSON."""
    data = []
    for thesis in theses:
        data.append(
            {
                "accession_number": thesis.accession_number,
                "title": thesis.title,
                "authors": thesis.authors,
                "corporate_author": thesis.corporate_author,
                "abstract": thesis.abstract,
                "date_published": thesis.date_published,
                "descriptors": thesis.descriptors,
                "report_number": thesis.report_number,
                "pages": thesis.pages,
                "degree_type": thesis.degree_type,
                "pdf_url": thesis.pdf_url,
                "citation_url": thesis.citation_url,
                "downloaded": thesis.downloaded,
                "download_path": thesis.download_path,
            }
        )
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logger.info("Exported %d theses to JSON: %s", len(theses), output_path)


def export_bibtex(theses: list, output_path: str):
    """Export theses to BibTeX."""
    content = generate_bibtex_file(theses)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    logger.info("Exported %d theses to BibTeX: %s", len(theses), output_path)


def export_citations_txt(theses: list, output_path: str, style: str = "apa"):
    """Export formatted citations to a text file."""
    formatter = to_apa7 if style == "apa" else to_chicago
    with open(output_path, "w", encoding="utf-8") as f:
        for thesis in theses:
            f.write(formatter(thesis))
            f.write("\n\n")
    logger.info("Exported %d %s citations to: %s", len(theses), style.upper(), output_path)
