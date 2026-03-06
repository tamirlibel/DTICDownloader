# DTICDownloader Python Rewrite — Military Thesis Collection Platform

## Overview
Rewrite the C# DTICDownloader as a Python application for systematic collection
of military theses from DTIC (Defense Technical Information Center). The tool
will scrape, catalog, download, deduplicate, and export thesis metadata and PDFs
with filtering by topic, institution, and date range.

## Architecture

```
dtic_downloader/
├── __init__.py
├── __main__.py              # CLI entry point (argparse)
├── config.py                # Configuration management (YAML + env vars)
├── models.py                # Data models (dataclasses)
├── scraper/
│   ├── __init__.py
│   ├── search.py            # DTIC search/discovery (requests + BeautifulSoup)
│   ├── metadata.py          # Document metadata extraction
│   └── throttle.py          # Rate limiter / polite scraping
├── database/
│   ├── __init__.py
│   └── store.py             # SQLite storage via SQLAlchemy
├── downloader/
│   ├── __init__.py
│   └── fetcher.py           # Async PDF downloader (aiohttp)
├── pipeline/
│   ├── __init__.py
│   ├── dedup.py             # Deduplication (title similarity + accession #)
│   ├── citations.py         # Citation generation (BibTeX, APA, Chicago)
│   └── export.py            # Export to CSV, JSON, BibTeX
├── config.yaml              # Default configuration
└── requirements.txt
tests/
├── __init__.py
├── test_scraper.py
├── test_database.py
├── test_pipeline.py
└── conftest.py
```

## Components

### 1. Configuration (`config.py` + `config.yaml`)
- YAML-based config with CLI overrides
- Settings: output dir, database path, download concurrency, rate limit delay,
  user-agent string, retry count, log level
- Replaces all hardcoded paths from original C# code

### 2. Data Models (`models.py`)
Thesis dataclass with fields:
- `accession_number` (DTIC AD number, e.g. ADA123456)
- `title`
- `authors` (list of personal authors)
- `corporate_author` (institution: NPS, AFIT, AWC, etc.)
- `abstract`
- `date_published`
- `descriptors` (subject tags)
- `report_number`
- `pdf_url`
- `citation_url`
- `pages`
- `degree_type` (MS, PhD, etc.)
- `downloaded` (bool)
- `download_path`
- `created_at`, `updated_at`

### 3. Search & Discovery (`scraper/search.py`)
- Target: `https://discover.dtic.mil/` search interface
- Also scrape: `https://apps.dtic.mil/sti/` for direct document access
- Build search queries with filters:
  - **Keywords/topic**: free-text search terms
  - **Institution**: corporate author filter (NPS, AFIT, AWC, ACSC, etc.)
  - **Date range**: start/end year
  - **Document type**: filter for theses/dissertations
- Paginate through search results
- Extract document links and accession numbers from result pages

### 4. Metadata Extraction (`scraper/metadata.py`)
- Scrape individual citation pages at `https://apps.dtic.mil/sti/citations/{accession_number}`
- Parse HTML with BeautifulSoup to extract all metadata fields
- Handle missing fields gracefully
- Retry logic with exponential backoff (fix infinite recursion from original)

### 5. Rate Limiting (`scraper/throttle.py`)
- Configurable delay between requests (default: 1-2 seconds)
- Respect robots.txt
- Exponential backoff on 429/503 responses
- Session-based request counting and logging

### 6. Database (`database/store.py`)
- SQLite via SQLAlchemy (replaces LiteDB)
- Full-text search on title, abstract, descriptors
- Query methods:
  - `search_by_tags(keywords)`
  - `search_by_institution(name)`
  - `search_by_date_range(start, end)`
  - `get_undownloaded()`
  - `get_duplicates()`
  - `get_statistics()`
- Migration support for schema changes

### 7. PDF Downloader (`downloader/fetcher.py`)
- Async downloads with `aiohttp` (configurable concurrency, default 5)
- Resume support (skip already-downloaded files)
- Progress bar with `tqdm`
- Checksum verification
- Organized file storage: `output/{institution}/{year}/{accession_number}.pdf`

### 8. Deduplication (`pipeline/dedup.py`)
- Primary: match on accession number
- Secondary: fuzzy title matching (difflib or rapidfuzz) with configurable threshold
- Report duplicates before removal
- Merge metadata from duplicate entries

### 9. Citation Generation (`pipeline/citations.py`)
- Generate citations in:
  - **BibTeX** (for LaTeX)
  - **APA 7th edition**
  - **Chicago/Turabian** (common for military writing)
- Template-based generation from thesis metadata
- Batch export all citations to `.bib` file

### 10. Export (`pipeline/export.py`)
- **CSV**: flat export of all metadata fields
- **JSON**: structured export with nested authors/descriptors
- **BibTeX**: via citations module
- Configurable field selection
- Filter exports by same criteria as search (topic, institution, date)

### 11. CLI Interface (`__main__.py`)
Commands via argparse subcommands:
```
dtic-thesis search --topic "cyber warfare" --institution NPS --year-from 2015
dtic-thesis scrape --topic "logistics" --institution AFIT --year-range 2010-2023
dtic-thesis download [--resume] [--concurrency 5]
dtic-thesis export --format csv --output theses.csv
dtic-thesis export --format bibtex --output theses.bib
dtic-thesis stats
dtic-thesis dedup [--dry-run]
```

## Dependencies (`requirements.txt`)
```
requests>=2.31
beautifulsoup4>=4.12
lxml>=5.0
aiohttp>=3.9
sqlalchemy>=2.0
pyyaml>=6.0
tqdm>=4.66
rapidfuzz>=3.5
```

## Implementation Order
1. `models.py` + `config.py` — foundation
2. `database/store.py` — persistence layer
3. `scraper/throttle.py` — rate limiting
4. `scraper/search.py` — DTIC search/discovery
5. `scraper/metadata.py` — metadata extraction
6. `downloader/fetcher.py` — PDF downloads
7. `pipeline/dedup.py` — deduplication
8. `pipeline/citations.py` — citation generation
9. `pipeline/export.py` — CSV/JSON/BibTeX export
10. `__main__.py` — CLI glue
11. Tests

## Key Improvements Over Original C#
- Configurable (no hardcoded paths)
- Proper error handling with retries and backoff
- Async downloads (faster, no infinite recursion)
- SQLite with full-text search (replaces LiteDB)
- Structured output directory
- Citation generation & export pipeline
- Deduplication
- CLI with subcommands (replaces fragile REPL)
- Cross-platform (no Windows-only paths)
- Comprehensive logging
