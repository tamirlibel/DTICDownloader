"""Tests for pipeline modules: dedup, citations, export."""

import json
import os

from dtic_downloader.pipeline.citations import to_apa7, to_bibtex, to_chicago
from dtic_downloader.pipeline.dedup import deduplicate, find_duplicates
from dtic_downloader.pipeline.export import export_csv, export_json


def test_find_duplicates(sample_theses):
    # ADA123456 and ADA345678 have similar titles about cyber + naval operations
    dupes = find_duplicates(sample_theses, title_threshold=70.0)
    assert len(dupes) >= 1
    accessions = {(d[0], d[1]) for d in dupes}
    assert ("ADA123456", "ADA345678") in accessions or ("ADA345678", "ADA123456") in accessions


def test_deduplicate(sample_theses):
    original_count = len(sample_theses)
    cleaned = deduplicate(sample_theses, title_threshold=70.0)
    assert len(cleaned) < original_count


def test_bibtex(sample_thesis):
    bib = to_bibtex(sample_thesis)
    assert "@mastersthesis{" in bib
    assert "ADA123456" in bib
    assert "Naval Postgraduate School" in bib
    assert sample_thesis.title in bib


def test_apa7(sample_thesis):
    citation = to_apa7(sample_thesis)
    assert "Smith," in citation
    assert "2022" in citation
    assert "Naval Postgraduate School" in citation


def test_chicago(sample_thesis):
    citation = to_chicago(sample_thesis)
    assert "Smith, John A." in citation
    assert "2022" in citation


def test_export_csv(sample_theses, tmp_dir):
    path = os.path.join(tmp_dir, "test.csv")
    export_csv(sample_theses, path)
    assert os.path.exists(path)
    with open(path) as f:
        lines = f.readlines()
    assert len(lines) == 4  # header + 3 rows


def test_export_json(sample_theses, tmp_dir):
    path = os.path.join(tmp_dir, "test.json")
    export_json(sample_theses, path)
    with open(path) as f:
        data = json.load(f)
    assert len(data) == 3
    assert data[0]["accession_number"] == "ADA123456"
