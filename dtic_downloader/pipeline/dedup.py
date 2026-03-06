"""Deduplication of thesis records."""

import logging
from collections import defaultdict

from rapidfuzz import fuzz

logger = logging.getLogger(__name__)


def find_duplicates(
    theses: list, title_threshold: float = 85.0
) -> list[tuple[str, str, float]]:
    """Find potential duplicate theses by accession number and fuzzy title matching.

    Returns list of (accession_a, accession_b, similarity_score) tuples.
    """
    duplicates = []

    # Group by normalized title for efficiency (avoid O(n^2) on full corpus)
    seen_accessions = set()
    for thesis in theses:
        if thesis.accession_number in seen_accessions:
            # Exact accession number duplicate
            duplicates.append((thesis.accession_number, thesis.accession_number, 100.0))
        seen_accessions.add(thesis.accession_number)

    # Fuzzy title matching — compare within institution groups to limit comparisons
    by_institution = defaultdict(list)
    for thesis in theses:
        key = thesis.corporate_author.lower().strip() if thesis.corporate_author else "unknown"
        by_institution[key].append(thesis)

    for institution, group in by_institution.items():
        for i, a in enumerate(group):
            for b in group[i + 1 :]:
                if a.accession_number == b.accession_number:
                    continue
                score = fuzz.ratio(a.title.lower(), b.title.lower())
                if score >= title_threshold:
                    duplicates.append(
                        (a.accession_number, b.accession_number, score)
                    )
                    logger.debug(
                        "Potential duplicate (%.1f%%): %s <-> %s",
                        score,
                        a.accession_number,
                        b.accession_number,
                    )

    return duplicates


def deduplicate(theses: list, title_threshold: float = 85.0) -> list:
    """Remove duplicate theses, preferring records with more metadata.

    Returns deduplicated list.
    """
    duplicates = find_duplicates(theses, title_threshold)

    # Build set of accessions to remove (keep the one with more metadata)
    to_remove = set()
    thesis_map = {t.accession_number: t for t in theses}

    for acc_a, acc_b, score in duplicates:
        if acc_a in to_remove or acc_b in to_remove:
            continue
        a = thesis_map.get(acc_a)
        b = thesis_map.get(acc_b)
        if not a or not b:
            continue

        # Score by metadata completeness
        score_a = _metadata_score(a)
        score_b = _metadata_score(b)

        if score_a >= score_b:
            to_remove.add(acc_b)
        else:
            to_remove.add(acc_a)

    removed = len(to_remove)
    result = [t for t in theses if t.accession_number not in to_remove]
    logger.info("Deduplication: removed %d duplicates, %d remaining", removed, len(result))
    return result


def _metadata_score(thesis) -> int:
    """Score a thesis by how complete its metadata is."""
    score = 0
    if thesis.title:
        score += 2
    if thesis.abstract:
        score += 3
    if thesis.authors:
        score += 2
    if thesis.corporate_author:
        score += 1
    if thesis.date_published:
        score += 1
    if thesis.descriptors:
        score += 1
    if thesis.pdf_url:
        score += 2
    if thesis.downloaded:
        score += 3
    return score
