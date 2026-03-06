"""Metadata extraction from DTIC citation pages."""

import logging
import re
from typing import Optional

from bs4 import BeautifulSoup

from dtic_downloader.models import Thesis

logger = logging.getLogger(__name__)


def extract_thesis_from_citation(html: str, citation_url: str = "") -> Optional[Thesis]:
    """Parse a DTIC citation page and extract thesis metadata.

    Citation pages are at: https://apps.dtic.mil/sti/citations/{accession_number}
    """
    soup = BeautifulSoup(html, "lxml")

    # Extract accession number from URL or page
    accession = ""
    if citation_url:
        match = re.search(r"(AD[A-Z]?\d{6,})", citation_url)
        if match:
            accession = match.group(1)

    if not accession:
        acc_el = soup.find(string=re.compile(r"AD[A-Z]?\d{6,}"))
        if acc_el:
            match = re.search(r"(AD[A-Z]?\d{6,})", str(acc_el))
            if match:
                accession = match.group(1)

    if not accession:
        logger.warning("Could not extract accession number from %s", citation_url)
        return None

    title = _extract_field(soup, "Title") or _extract_title_tag(soup)
    if not title:
        logger.warning("No title found for %s", accession)
        return None

    authors = _extract_list_field(soup, "Personal Author", separator=";")
    corporate_author = _extract_field(soup, "Corporate Author") or ""
    abstract = _extract_field(soup, "Abstract") or ""
    date_published = _extract_field(soup, "Report Date") or ""
    descriptors = _extract_list_field(soup, "Descriptors")
    report_number = _extract_field(soup, "Report Number") or ""
    pages_str = _extract_field(soup, "Pages") or ""
    degree_type = _extract_field(soup, "Degree Type") or ""

    pages = None
    if pages_str:
        match = re.search(r"(\d+)", pages_str)
        if match:
            pages = int(match.group(1))

    # Find PDF URL
    pdf_url = ""
    pdf_link = soup.find("a", href=re.compile(r"\.pdf", re.IGNORECASE))
    if pdf_link:
        href = pdf_link.get("href", "")
        if href.startswith("/"):
            pdf_url = f"https://apps.dtic.mil{href}"
        elif href.startswith("http"):
            pdf_url = href

    return Thesis(
        accession_number=accession,
        title=title.strip(),
        authors=authors,
        corporate_author=corporate_author.strip(),
        abstract=abstract.strip(),
        date_published=date_published.strip(),
        descriptors=descriptors,
        report_number=report_number.strip(),
        pdf_url=pdf_url,
        citation_url=citation_url,
        pages=pages,
        degree_type=degree_type.strip(),
    )


def _extract_field(soup: BeautifulSoup, label: str) -> Optional[str]:
    """Extract a labeled field value from a DTIC citation page.

    Handles multiple HTML patterns used across DTIC pages:
    - <dt>Label</dt><dd>Value</dd>
    - <strong>Label:</strong> Value
    - <th>Label</th><td>Value</td>
    """
    # Pattern 1: dt/dd pairs
    dt = soup.find("dt", string=re.compile(rf"^\s*{re.escape(label)}", re.IGNORECASE))
    if dt:
        dd = dt.find_next_sibling("dd")
        if dd:
            return dd.get_text(strip=True)

    # Pattern 2: strong/bold label
    strong = soup.find(
        ["strong", "b"], string=re.compile(rf"^\s*{re.escape(label)}", re.IGNORECASE)
    )
    if strong:
        parent = strong.parent
        if parent:
            text = parent.get_text(strip=True)
            # Remove the label prefix
            text = re.sub(rf"^{re.escape(label)}\s*:?\s*", "", text, flags=re.IGNORECASE)
            return text

    # Pattern 3: table th/td pairs
    th = soup.find("th", string=re.compile(rf"^\s*{re.escape(label)}", re.IGNORECASE))
    if th:
        td = th.find_next_sibling("td")
        if td:
            return td.get_text(strip=True)

    return None


def _extract_list_field(
    soup: BeautifulSoup, label: str, separator: str = ";,"
) -> list[str]:
    """Extract a field that may contain a separated list.

    Args:
        separator: Characters to split on. Default splits on both ; and ,.
                   Use ";" alone for fields like authors where names contain commas.
    """
    raw = _extract_field(soup, label)
    if not raw:
        return []
    pattern = f"[{re.escape(separator)}]"
    items = re.split(pattern, raw)
    return [item.strip() for item in items if item.strip()]


def _extract_title_tag(soup: BeautifulSoup) -> Optional[str]:
    """Fallback: extract title from <title> or <h1> tag."""
    h1 = soup.find("h1")
    if h1:
        return h1.get_text(strip=True)
    title_tag = soup.find("title")
    if title_tag:
        text = title_tag.get_text(strip=True)
        # Remove " - DTIC" suffix
        return re.sub(r"\s*[-–]\s*DTIC.*$", "", text)
    return None
