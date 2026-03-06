"""CLI entry point for DTIC Military Thesis Downloader."""

import argparse
import logging
import sys

from dtic_downloader.config import Config


def setup_logging(level: str = "INFO"):
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def cmd_search(args, config):
    """Search DTIC and display results."""
    from dtic_downloader.scraper.search import DTICSearcher

    with DTICSearcher(config) as searcher:
        results = searcher.search(
            topic=args.topic or "",
            institution=args.institution or "",
            year_from=args.year_from,
            year_to=args.year_to,
            max_results=args.max_results,
        )

    print(f"\nFound {len(results)} results:\n")
    for r in results:
        print(f"  {r['accession_number']}  {r['title'][:80]}")
    print()


def cmd_scrape(args, config):
    """Search DTIC and scrape full metadata into the database."""
    from dtic_downloader.database.store import ThesisStore
    from dtic_downloader.scraper.search import DTICSearcher

    store = ThesisStore(config.database_path)

    with DTICSearcher(config) as searcher:
        theses = searcher.scrape_all(
            topic=args.topic or "",
            institution=args.institution or "",
            year_from=args.year_from,
            year_to=args.year_to,
            max_results=args.max_results,
        )

    new_count = 0
    for thesis in theses:
        is_new = store.upsert(thesis)
        if is_new:
            new_count += 1

    print(f"\nScraped {len(theses)} theses ({new_count} new, {len(theses) - new_count} updated)")
    stats = store.statistics()
    print(f"Database total: {stats['total_theses']} theses")


def cmd_download(args, config):
    """Download PDFs for theses in the database."""
    from dtic_downloader.database.store import ThesisStore
    from dtic_downloader.downloader.fetcher import download_all

    store = ThesisStore(config.database_path)
    theses = store.get_undownloaded(limit=args.limit or 500)

    if not theses:
        print("No pending downloads.")
        return

    print(f"Downloading {len(theses)} PDFs (concurrency: {config.download_concurrency})...\n")
    results = download_all(theses, config)

    for accession, path in results.items():
        store.mark_downloaded(accession, path)

    print(f"\nDownloaded {len(results)}/{len(theses)} PDFs")


def cmd_export(args, config):
    """Export thesis metadata."""
    from dtic_downloader.database.store import ThesisStore
    from dtic_downloader.pipeline.export import (
        export_bibtex,
        export_citations_txt,
        export_csv,
        export_json,
    )

    store = ThesisStore(config.database_path)
    theses = store.get_all()

    if not theses:
        print("No theses in database. Run 'scrape' first.")
        return

    output = args.output
    fmt = args.format

    if fmt == "csv":
        export_csv(theses, output)
    elif fmt == "json":
        export_json(theses, output)
    elif fmt == "bibtex":
        export_bibtex(theses, output)
    elif fmt == "apa":
        export_citations_txt(theses, output, style="apa")
    elif fmt == "chicago":
        export_citations_txt(theses, output, style="chicago")

    print(f"Exported {len(theses)} theses to {output}")


def cmd_dedup(args, config):
    """Find and remove duplicate theses."""
    from dtic_downloader.database.store import ThesisStore
    from dtic_downloader.pipeline.dedup import find_duplicates

    store = ThesisStore(config.database_path)
    theses = store.get_all()

    duplicates = find_duplicates(theses, title_threshold=args.threshold)

    if not duplicates:
        print("No duplicates found.")
        return

    print(f"\nFound {len(duplicates)} potential duplicate pairs:\n")
    for acc_a, acc_b, score in duplicates:
        a = store.get_by_accession(acc_a)
        b = store.get_by_accession(acc_b)
        print(f"  [{score:.0f}%] {acc_a}: {a.title[:60] if a else '?'}")
        print(f"       {acc_b}: {b.title[:60] if b else '?'}")
        print()

    if args.dry_run:
        print("(dry run — no changes made)")
    else:
        from dtic_downloader.pipeline.dedup import deduplicate

        cleaned = deduplicate(theses, title_threshold=args.threshold)
        removed = len(theses) - len(cleaned)
        print(f"Removed {removed} duplicates.")


def cmd_stats(args, config):
    """Display collection statistics."""
    from dtic_downloader.database.store import ThesisStore

    store = ThesisStore(config.database_path)
    stats = store.statistics()

    print("\n=== DTIC Thesis Collection Statistics ===")
    print(f"  Total theses:        {stats['total_theses']}")
    print(f"  Downloaded PDFs:     {stats['downloaded']}")
    print(f"  Pending download:    {stats['pending_download']}")
    print(f"  Unique institutions: {stats['unique_institutions']}")
    print()


def main():
    parser = argparse.ArgumentParser(
        prog="dtic-thesis",
        description="DTIC Military Thesis Downloader — systematic collection of military theses",
    )
    parser.add_argument("--config", help="Path to config YAML file")
    parser.add_argument("--db", help="Database path override")
    parser.add_argument("--log-level", default="INFO", help="Logging level")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # search
    p_search = subparsers.add_parser("search", help="Search DTIC for theses")
    p_search.add_argument("--topic", "-t", help="Topic or keywords")
    p_search.add_argument("--institution", "-i", help="Institution abbreviation (NPS, AFIT, etc.)")
    p_search.add_argument("--year-from", type=int, help="Start year")
    p_search.add_argument("--year-to", type=int, help="End year")
    p_search.add_argument("--max-results", type=int, default=50, help="Max results")

    # scrape
    p_scrape = subparsers.add_parser("scrape", help="Search and scrape full metadata")
    p_scrape.add_argument("--topic", "-t", help="Topic or keywords")
    p_scrape.add_argument("--institution", "-i", help="Institution abbreviation")
    p_scrape.add_argument("--year-from", type=int, help="Start year")
    p_scrape.add_argument("--year-to", type=int, help="End year")
    p_scrape.add_argument("--max-results", type=int, default=100, help="Max results")

    # download
    p_download = subparsers.add_parser("download", help="Download pending PDFs")
    p_download.add_argument("--limit", type=int, help="Max PDFs to download")
    p_download.add_argument("--concurrency", type=int, help="Concurrent downloads")

    # export
    p_export = subparsers.add_parser("export", help="Export metadata")
    p_export.add_argument(
        "--format", "-f",
        choices=["csv", "json", "bibtex", "apa", "chicago"],
        required=True,
        help="Export format",
    )
    p_export.add_argument("--output", "-o", required=True, help="Output file path")

    # dedup
    p_dedup = subparsers.add_parser("dedup", help="Find/remove duplicates")
    p_dedup.add_argument("--dry-run", action="store_true", help="Show duplicates without removing")
    p_dedup.add_argument("--threshold", type=float, default=85.0, help="Title similarity threshold (0-100)")

    # stats
    subparsers.add_parser("stats", help="Show collection statistics")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    setup_logging(args.log_level)
    config = Config.load(args.config)

    if args.db:
        config.database_path = args.db

    if args.command == "download" and hasattr(args, "concurrency") and args.concurrency:
        config.download_concurrency = args.concurrency

    commands = {
        "search": cmd_search,
        "scrape": cmd_scrape,
        "download": cmd_download,
        "export": cmd_export,
        "dedup": cmd_dedup,
        "stats": cmd_stats,
    }

    commands[args.command](args, config)


if __name__ == "__main__":
    main()
