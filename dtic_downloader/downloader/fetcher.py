"""Async PDF downloader with progress tracking."""

import asyncio
import logging
import os
import re
from pathlib import Path
from typing import Optional

import aiohttp
from tqdm import tqdm

from dtic_downloader.config import Config
from dtic_downloader.models import INSTITUTIONS

logger = logging.getLogger(__name__)


def _sanitize_dirname(name: str) -> str:
    """Make a string safe for use as a directory name."""
    return re.sub(r"[^\w\s-]", "", name).strip()[:50]


def _build_output_path(config: Config, thesis) -> str:
    """Build organized output path: output/{institution}/{year}/{accession}.pdf"""
    base = Path(config.output_dir)

    # Determine institution folder
    institution = "unknown"
    for abbrev, full_name in INSTITUTIONS.items():
        if full_name.lower() in (thesis.corporate_author or "").lower():
            institution = abbrev
            break
    else:
        if thesis.corporate_author:
            institution = _sanitize_dirname(thesis.corporate_author)

    # Determine year folder
    year = "unknown"
    if thesis.date_published:
        match = re.search(r"(\d{4})", thesis.date_published)
        if match:
            year = match.group(1)

    path = base / institution / year
    path.mkdir(parents=True, exist_ok=True)
    return str(path / f"{thesis.accession_number}.pdf")


async def _download_one(
    session: aiohttp.ClientSession,
    thesis,
    output_path: str,
    semaphore: asyncio.Semaphore,
    pbar: tqdm,
) -> Optional[str]:
    """Download a single PDF."""
    if not thesis.pdf_url:
        logger.warning("No PDF URL for %s", thesis.accession_number)
        return None

    if os.path.exists(output_path):
        logger.debug("Already downloaded: %s", output_path)
        pbar.update(1)
        return output_path

    async with semaphore:
        try:
            async with session.get(thesis.pdf_url) as response:
                if response.status != 200:
                    logger.warning(
                        "HTTP %d downloading %s",
                        response.status,
                        thesis.accession_number,
                    )
                    pbar.update(1)
                    return None

                content = await response.read()
                # Basic PDF validation
                if not content[:5] == b"%PDF-":
                    logger.warning(
                        "Invalid PDF content for %s", thesis.accession_number
                    )
                    pbar.update(1)
                    return None

                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                with open(output_path, "wb") as f:
                    f.write(content)

                logger.debug("Downloaded: %s", output_path)
                pbar.update(1)
                return output_path

        except Exception as e:
            logger.error("Download failed for %s: %s", thesis.accession_number, e)
            pbar.update(1)
            return None


async def download_batch(
    theses: list, config: Optional[Config] = None
) -> dict[str, str]:
    """Download PDFs for a batch of theses asynchronously.

    Returns dict mapping accession_number -> download_path for successful downloads.
    """
    config = config or Config()
    semaphore = asyncio.Semaphore(config.download_concurrency)
    results = {}

    connector = aiohttp.TCPConnector(limit=config.download_concurrency)
    timeout = aiohttp.ClientTimeout(total=config.request_timeout * 3)
    headers = {"User-Agent": config.user_agent}

    async with aiohttp.ClientSession(
        connector=connector, timeout=timeout, headers=headers
    ) as session:
        with tqdm(total=len(theses), desc="Downloading PDFs", unit="file") as pbar:
            tasks = []
            for thesis in theses:
                output_path = _build_output_path(config, thesis)
                tasks.append(
                    _download_one(session, thesis, output_path, semaphore, pbar)
                )

            paths = await asyncio.gather(*tasks, return_exceptions=True)

            for thesis, path in zip(theses, paths):
                if isinstance(path, str):
                    results[thesis.accession_number] = path
                elif isinstance(path, Exception):
                    logger.error(
                        "Exception downloading %s: %s",
                        thesis.accession_number,
                        path,
                    )

    logger.info("Downloaded %d/%d PDFs", len(results), len(theses))
    return results


def download_all(theses: list, config: Optional[Config] = None) -> dict[str, str]:
    """Synchronous wrapper around async download_batch."""
    return asyncio.run(download_batch(theses, config))
