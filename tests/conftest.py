"""Shared test fixtures."""

import os
import tempfile

import pytest

from dtic_downloader.config import Config
from dtic_downloader.models import Thesis


@pytest.fixture
def tmp_dir():
    with tempfile.TemporaryDirectory() as d:
        yield d


@pytest.fixture
def config(tmp_dir):
    return Config(
        output_dir=os.path.join(tmp_dir, "output"),
        database_path=os.path.join(tmp_dir, "test.db"),
    )


@pytest.fixture
def sample_thesis():
    return Thesis(
        accession_number="ADA123456",
        title="Cyber Warfare Strategies in Modern Naval Operations",
        authors=["Smith, John A.", "Jones, Mary B."],
        corporate_author="Naval Postgraduate School",
        abstract="This thesis examines cyber warfare strategies...",
        date_published="2022-03",
        descriptors=["cyber warfare", "naval operations", "information security"],
        report_number="NPS-CS-22-001",
        pdf_url="https://apps.dtic.mil/sti/tr/pdf/ADA123456.pdf",
        citation_url="https://apps.dtic.mil/sti/citations/ADA123456",
        pages=120,
        degree_type="MS",
    )


@pytest.fixture
def sample_theses():
    return [
        Thesis(
            accession_number="ADA123456",
            title="Cyber Warfare Strategies in Modern Naval Operations",
            authors=["Smith, John A."],
            corporate_author="Naval Postgraduate School",
            abstract="This thesis examines cyber warfare strategies...",
            date_published="2022-03",
            descriptors=["cyber warfare"],
            pdf_url="https://apps.dtic.mil/sti/tr/pdf/ADA123456.pdf",
            degree_type="MS",
        ),
        Thesis(
            accession_number="ADA789012",
            title="Supply Chain Resilience in Military Logistics",
            authors=["Brown, Alice C."],
            corporate_author="Air Force Institute of Technology",
            abstract="An analysis of supply chain...",
            date_published="2021-06",
            descriptors=["logistics", "supply chain"],
            pdf_url="https://apps.dtic.mil/sti/tr/pdf/ADA789012.pdf",
            degree_type="PhD",
        ),
        Thesis(
            accession_number="ADA345678",
            title="Cybersecurity Strategies in Modern Naval Operations",
            authors=["Williams, Bob D."],
            corporate_author="Naval Postgraduate School",
            abstract="This thesis studies cybersecurity strategies...",
            date_published="2022-09",
            descriptors=["cybersecurity"],
            pdf_url="",
            degree_type="MS",
        ),
    ]
