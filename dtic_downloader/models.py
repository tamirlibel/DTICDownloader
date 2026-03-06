"""Data models for DTIC thesis metadata."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Thesis:
    """Represents a military thesis from DTIC."""

    accession_number: str  # e.g. ADA123456
    title: str
    authors: list[str] = field(default_factory=list)
    corporate_author: str = ""  # Institution: NPS, AFIT, AWC, etc.
    abstract: str = ""
    date_published: Optional[str] = None  # YYYY-MM or YYYY
    descriptors: list[str] = field(default_factory=list)
    report_number: str = ""
    pdf_url: str = ""
    citation_url: str = ""
    pages: Optional[int] = None
    degree_type: str = ""  # MS, PhD, etc.
    downloaded: bool = False
    download_path: str = ""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        now = datetime.utcnow()
        if self.created_at is None:
            self.created_at = now
        if self.updated_at is None:
            self.updated_at = now


# Known military institutions and their DTIC corporate author names
INSTITUTIONS = {
    "NPS": "Naval Postgraduate School",
    "AFIT": "Air Force Institute of Technology",
    "AWC": "Army War College",
    "NWC": "Naval War College",
    "ACSC": "Air Command and Staff College",
    "CGSC": "Command and General Staff College",
    "USMA": "United States Military Academy",
    "USNA": "United States Naval Academy",
    "USAFA": "United States Air Force Academy",
    "NDU": "National Defense University",
    "JSOU": "Joint Special Operations University",
    "MCU": "Marine Corps University",
}
