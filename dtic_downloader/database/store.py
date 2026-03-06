"""SQLite storage layer for thesis metadata using SQLAlchemy."""

import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import Session, declarative_base, sessionmaker

logger = logging.getLogger(__name__)

Base = declarative_base()


class ThesisRecord(Base):
    __tablename__ = "theses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    accession_number = Column(String(20), unique=True, nullable=False, index=True)
    title = Column(Text, nullable=False)
    authors = Column(Text, default="")  # JSON list
    corporate_author = Column(String(200), default="", index=True)
    abstract = Column(Text, default="")
    date_published = Column(String(20), default="", index=True)
    descriptors = Column(Text, default="")  # JSON list
    report_number = Column(String(100), default="")
    pdf_url = Column(Text, default="")
    citation_url = Column(Text, default="")
    pages = Column(Integer, nullable=True)
    degree_type = Column(String(20), default="")
    downloaded = Column(Boolean, default=False)
    download_path = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ThesisStore:
    """SQLite-backed thesis metadata store."""

    def __init__(self, db_path: str = "theses.db"):
        self.engine = create_engine(f"sqlite:///{db_path}", echo=False)
        Base.metadata.create_all(self.engine)
        self._Session = sessionmaker(bind=self.engine)

    def _session(self) -> Session:
        return self._Session()

    def _thesis_to_record(self, thesis) -> ThesisRecord:
        import json

        return ThesisRecord(
            accession_number=thesis.accession_number,
            title=thesis.title,
            authors=json.dumps(thesis.authors),
            corporate_author=thesis.corporate_author,
            abstract=thesis.abstract,
            date_published=thesis.date_published or "",
            descriptors=json.dumps(thesis.descriptors),
            report_number=thesis.report_number,
            pdf_url=thesis.pdf_url,
            citation_url=thesis.citation_url,
            pages=thesis.pages,
            degree_type=thesis.degree_type,
            downloaded=thesis.downloaded,
            download_path=thesis.download_path,
            created_at=thesis.created_at,
            updated_at=thesis.updated_at,
        )

    def _record_to_thesis(self, record: ThesisRecord):
        import json

        from dtic_downloader.models import Thesis

        return Thesis(
            accession_number=record.accession_number,
            title=record.title,
            authors=json.loads(record.authors) if record.authors else [],
            corporate_author=record.corporate_author or "",
            abstract=record.abstract or "",
            date_published=record.date_published or None,
            descriptors=json.loads(record.descriptors) if record.descriptors else [],
            report_number=record.report_number or "",
            pdf_url=record.pdf_url or "",
            citation_url=record.citation_url or "",
            pages=record.pages,
            degree_type=record.degree_type or "",
            downloaded=record.downloaded or False,
            download_path=record.download_path or "",
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    def upsert(self, thesis) -> bool:
        """Insert or update a thesis. Returns True if new, False if updated."""
        import json

        with self._session() as session:
            existing = (
                session.query(ThesisRecord)
                .filter_by(accession_number=thesis.accession_number)
                .first()
            )
            if existing:
                existing.title = thesis.title
                existing.authors = json.dumps(thesis.authors)
                existing.corporate_author = thesis.corporate_author
                existing.abstract = thesis.abstract
                existing.date_published = thesis.date_published or ""
                existing.descriptors = json.dumps(thesis.descriptors)
                existing.report_number = thesis.report_number
                existing.pdf_url = thesis.pdf_url
                existing.citation_url = thesis.citation_url
                existing.pages = thesis.pages
                existing.degree_type = thesis.degree_type
                existing.downloaded = thesis.downloaded
                existing.download_path = thesis.download_path
                existing.updated_at = datetime.utcnow()
                session.commit()
                return False
            else:
                session.add(self._thesis_to_record(thesis))
                session.commit()
                return True

    def get_by_accession(self, accession_number: str):
        """Get a thesis by its accession number."""
        with self._session() as session:
            record = (
                session.query(ThesisRecord)
                .filter_by(accession_number=accession_number)
                .first()
            )
            return self._record_to_thesis(record) if record else None

    def search_by_keywords(self, keywords: str, limit: int = 100) -> list:
        """Search theses by keywords in title, abstract, and descriptors."""
        with self._session() as session:
            pattern = f"%{keywords}%"
            records = (
                session.query(ThesisRecord)
                .filter(
                    ThesisRecord.title.ilike(pattern)
                    | ThesisRecord.abstract.ilike(pattern)
                    | ThesisRecord.descriptors.ilike(pattern)
                )
                .limit(limit)
                .all()
            )
            return [self._record_to_thesis(r) for r in records]

    def search_by_institution(self, institution: str, limit: int = 500) -> list:
        """Search theses by corporate author / institution."""
        with self._session() as session:
            pattern = f"%{institution}%"
            records = (
                session.query(ThesisRecord)
                .filter(ThesisRecord.corporate_author.ilike(pattern))
                .limit(limit)
                .all()
            )
            return [self._record_to_thesis(r) for r in records]

    def search_by_date_range(
        self, start_year: int, end_year: int, limit: int = 500
    ) -> list:
        """Search theses published within a year range."""
        with self._session() as session:
            records = (
                session.query(ThesisRecord)
                .filter(
                    ThesisRecord.date_published >= str(start_year),
                    ThesisRecord.date_published <= str(end_year + 1),
                )
                .limit(limit)
                .all()
            )
            return [self._record_to_thesis(r) for r in records]

    def get_undownloaded(self, limit: int = 500) -> list:
        """Get theses that haven't been downloaded yet."""
        with self._session() as session:
            records = (
                session.query(ThesisRecord)
                .filter_by(downloaded=False)
                .filter(ThesisRecord.pdf_url != "")
                .limit(limit)
                .all()
            )
            return [self._record_to_thesis(r) for r in records]

    def mark_downloaded(self, accession_number: str, download_path: str):
        """Mark a thesis as downloaded."""
        with self._session() as session:
            record = (
                session.query(ThesisRecord)
                .filter_by(accession_number=accession_number)
                .first()
            )
            if record:
                record.downloaded = True
                record.download_path = download_path
                record.updated_at = datetime.utcnow()
                session.commit()

    def get_all(self, limit: Optional[int] = None) -> list:
        """Get all theses."""
        with self._session() as session:
            query = session.query(ThesisRecord)
            if limit:
                query = query.limit(limit)
            return [self._record_to_thesis(r) for r in query.all()]

    def count(self) -> int:
        """Count total theses in database."""
        with self._session() as session:
            return session.query(ThesisRecord).count()

    def statistics(self) -> dict:
        """Get collection statistics."""
        with self._session() as session:
            total = session.query(ThesisRecord).count()
            downloaded = (
                session.query(ThesisRecord).filter_by(downloaded=True).count()
            )
            institutions = (
                session.query(ThesisRecord.corporate_author)
                .distinct()
                .count()
            )
            return {
                "total_theses": total,
                "downloaded": downloaded,
                "pending_download": total - downloaded,
                "unique_institutions": institutions,
            }
