"""Citation generation in BibTeX, APA 7, and Chicago/Turabian formats."""

import re
from typing import Optional


def to_bibtex(thesis) -> str:
    """Generate BibTeX entry for a thesis."""
    # Build citation key: LastName_Year_AccessionNumber
    first_author = thesis.authors[0] if thesis.authors else "Unknown"
    last_name = first_author.split(",")[0].split()[-1] if first_author else "Unknown"
    year = _extract_year(thesis.date_published) or "n.d."
    key = re.sub(r"[^\w]", "", f"{last_name}_{year}_{thesis.accession_number}")

    lines = [f"@mastersthesis{{{key},"]
    lines.append(f"  title     = {{{thesis.title}}},")

    if thesis.authors:
        lines.append(f"  author    = {{{' and '.join(thesis.authors)}}},")

    lines.append(f"  year      = {{{year}}},")

    if thesis.corporate_author:
        lines.append(f"  school    = {{{thesis.corporate_author}}},")

    if thesis.degree_type:
        lines.append(f"  type      = {{{thesis.degree_type} thesis}},")

    if thesis.pages:
        lines.append(f"  pages     = {{{thesis.pages}}},")

    if thesis.descriptors:
        lines.append(f"  keywords  = {{{'; '.join(thesis.descriptors)}}},")

    lines.append(f"  note      = {{DTIC Accession Number: {thesis.accession_number}}},")

    if thesis.pdf_url:
        lines.append(f"  url       = {{{thesis.pdf_url}}},")

    if thesis.abstract:
        # Truncate very long abstracts in BibTeX
        abstract = thesis.abstract[:500]
        abstract = abstract.replace("{", "\\{").replace("}", "\\}")
        lines.append(f"  abstract  = {{{abstract}}},")

    lines.append("}")
    return "\n".join(lines)


def to_apa7(thesis) -> str:
    """Generate APA 7th edition citation for a thesis."""
    # Authors
    if thesis.authors:
        authors_str = _format_apa_authors(thesis.authors)
    else:
        authors_str = "Unknown Author"

    # Year
    year = _extract_year(thesis.date_published) or "n.d."

    # Title (italicized in APA)
    title = thesis.title.rstrip(".")

    # Degree and institution
    degree = thesis.degree_type or "Master's thesis"
    institution = thesis.corporate_author or "Unknown Institution"

    # DTIC reference
    dtic_ref = f"DTIC ({thesis.accession_number})"

    citation = f"{authors_str} ({year}). *{title}* [{degree}, {institution}]. {dtic_ref}."

    if thesis.pdf_url:
        citation += f" {thesis.pdf_url}"

    return citation


def to_chicago(thesis) -> str:
    """Generate Chicago/Turabian citation for a thesis."""
    # Authors
    if thesis.authors:
        authors_str = _format_chicago_authors(thesis.authors)
    else:
        authors_str = "Unknown Author"

    # Year
    year = _extract_year(thesis.date_published) or "n.d."

    # Title (in quotes for Chicago)
    title = thesis.title.rstrip(".")

    # Degree and institution
    degree = thesis.degree_type or "Master's thesis"
    institution = thesis.corporate_author or "Unknown Institution"

    citation = f'{authors_str}. "{title}." {degree}, {institution}, {year}.'

    if thesis.accession_number:
        citation += f" DTIC, {thesis.accession_number}."

    if thesis.pdf_url:
        citation += f" {thesis.pdf_url}."

    return citation


def generate_bibtex_file(theses: list) -> str:
    """Generate a complete .bib file content for all theses."""
    entries = [to_bibtex(t) for t in theses]
    return "\n\n".join(entries) + "\n"


def _extract_year(date_str: Optional[str]) -> Optional[str]:
    if not date_str:
        return None
    match = re.search(r"(\d{4})", date_str)
    return match.group(1) if match else None


def _format_apa_authors(authors: list[str]) -> str:
    """Format author list in APA style: Last, F. M., & Last, F. M."""
    formatted = []
    for author in authors[:20]:  # APA limits to 20 authors
        parts = author.strip().split(",")
        if len(parts) >= 2:
            last = parts[0].strip()
            initials = "".join(
                f" {w[0]}." for w in parts[1].strip().split() if w
            )
            formatted.append(f"{last},{initials}")
        else:
            formatted.append(author.strip())

    if len(formatted) == 1:
        return formatted[0]
    elif len(formatted) == 2:
        return f"{formatted[0]}, & {formatted[1]}"
    else:
        return ", ".join(formatted[:-1]) + f", & {formatted[-1]}"


def _format_chicago_authors(authors: list[str]) -> str:
    """Format author list in Chicago style."""
    if not authors:
        return "Unknown Author"
    if len(authors) == 1:
        return authors[0].strip()
    elif len(authors) == 2:
        return f"{authors[0].strip()} and {authors[1].strip()}"
    else:
        return f"{authors[0].strip()} et al."
