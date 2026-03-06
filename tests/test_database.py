"""Tests for the database store."""

from dtic_downloader.database.store import ThesisStore


def test_upsert_new(config, sample_thesis):
    store = ThesisStore(config.database_path)
    assert store.upsert(sample_thesis) is True
    assert store.count() == 1


def test_upsert_update(config, sample_thesis):
    store = ThesisStore(config.database_path)
    store.upsert(sample_thesis)
    sample_thesis.title = "Updated Title"
    assert store.upsert(sample_thesis) is False
    result = store.get_by_accession("ADA123456")
    assert result.title == "Updated Title"


def test_search_by_keywords(config, sample_theses):
    store = ThesisStore(config.database_path)
    for t in sample_theses:
        store.upsert(t)
    results = store.search_by_keywords("cyber")
    assert len(results) >= 2


def test_search_by_institution(config, sample_theses):
    store = ThesisStore(config.database_path)
    for t in sample_theses:
        store.upsert(t)
    results = store.search_by_institution("Naval Postgraduate")
    assert len(results) == 2


def test_search_by_date_range(config, sample_theses):
    store = ThesisStore(config.database_path)
    for t in sample_theses:
        store.upsert(t)
    results = store.search_by_date_range(2022, 2023)
    assert len(results) == 2


def test_get_undownloaded(config, sample_theses):
    store = ThesisStore(config.database_path)
    for t in sample_theses:
        store.upsert(t)
    results = store.get_undownloaded()
    # Only 2 have pdf_url set
    assert len(results) == 2


def test_mark_downloaded(config, sample_thesis):
    store = ThesisStore(config.database_path)
    store.upsert(sample_thesis)
    store.mark_downloaded("ADA123456", "/path/to/file.pdf")
    result = store.get_by_accession("ADA123456")
    assert result.downloaded is True
    assert result.download_path == "/path/to/file.pdf"


def test_statistics(config, sample_theses):
    store = ThesisStore(config.database_path)
    for t in sample_theses:
        store.upsert(t)
    stats = store.statistics()
    assert stats["total_theses"] == 3
    assert stats["downloaded"] == 0
    assert stats["pending_download"] == 3
