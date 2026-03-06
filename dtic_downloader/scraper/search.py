"""DTIC search and discovery — scrape search results for thesis listings."""

import logging
import re
from typing import Optional
from urllib.parse import urlencode, urljoin

from bs4 import BeautifulSoup

from dtic_downloader.config import Config
from dtic_downloader.models import INSTITUTIONS, Thesis
from dtic_downloader.scraper.metadata import extract_thesis_from_citation
from dtic_downloader.scraper.throttle import ThrottledSession

logger = logging.getLogger(__name__)


class DTICSearcher:
    """Search DTIC for military theses."""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.http = ThrottledSession(
            delay=self.config.rate_limit_delay,
            max_retries=self.config.max_retries,
            backoff=self.config.retry_backoff,
            user_agent=self.config.user_agent,
            timeout=self.config.request_timeout,
        )

    def search(
        self,
        topic: str = "",
        institution: str = "",
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        max_results: int = 200,
    ) -> list[dict]:
        """Search DTIC for theses matching the given criteria.

        Returns a list of dicts with keys: accession_number, title, citation_url.
        """
        query_parts = []
        if topic:
            query_parts.append(topic)

        # Add thesis/dissertation to narrow results
        query_parts.append("thesis OR dissertation")

        # Resolve institution shorthand to full name
        if institution:
            inst_name = INSTITUTIONS.get(institution.upper(), institution)
            query_parts.append(f'"{inst_name}"')

        query = " ".join(query_parts)

        logger.info("Searching DTIC for: %s", query)
        results = []
        page = 0

        while len(results) < max_results:
            page_results = self._search_page(query, page, year_from, year_to)
            if not page_results:
                break
            results.extend(page_results)
            logger.info(
                "Found %d results so far (page %d)", len(results), page + 1
            )
            page += 1

        return results[:max_results]

    def _search_page(
        self,
        query: str,
        page: int,
        year_from: Optional[int],
        year_to: Optional[int],
    ) -> list[dict]:
        """Fetch one page of search results from DTIC."""
        params = {"q": query, "p": page}
        if year_from:
            params["df"] = str(year_from)
        if year_to:
            params["dt"] = str(year_to)

        url = f"{self.config.search_base_url}/results/?{urlencode(params)}"
        logger.debug("Fetching search page: %s", url)

        try:
            response = self.http.get(url)
        except Exception as e:
            logger.error("Search request failed: %s", e)
            return []

        soup = BeautifulSoup(response.text, "lxml")
        results = []

        # Extract result links — DTIC search results typically contain links
        # to citation pages with accession numbers
        for link in soup.find_all("a", href=True):
            href = link["href"]
            # Match citation URLs containing accession numbers
            match = re.search(r"/citations/(AD[A-Z]?\d{6,})", href)
            if match:
                accession = match.group(1)
                title = link.get_text(strip=True) or accession
                citation_url = urljoin(self.config.apps_base_url, f"/sti/citations/{accession}")
                results.append(
                    {
                        "accession_number": accession,
                        "title": title,
                        "citation_url": citation_url,
                    }
                )

        # Also try alternate link patterns (direct PDF links, tr/ paths)
        for link in soup.find_all("a", href=re.compile(r"AD[A-Z]?\d{6,}")):
            href = link["href"]
            match = re.search(r"(AD[A-Z]?\d{6,})", href)
            if match:
                accession = match.group(1)
                # Skip if we already have this one
                if any(r["accession_number"] == accession for r in results):
                    continue
                title = link.get_text(strip=True) or accession
                citation_url = f"{self.config.apps_base_url}/sti/citations/{accession}"
                results.append(
                    {
                        "accession_number": accession,
                        "title": title,
                        "citation_url": citation_url,
                    }
                )

        return results

    def scrape_metadata(self, citation_url: str) -> Optional[Thesis]:
        """Scrape full metadata from a DTIC citation page."""
        logger.debug("Scraping citation: %s", citation_url)
        try:
            response = self.http.get(citation_url)
            return extract_thesis_from_citation(response.text, citation_url)
        except Exception as e:
            logger.error("Failed to scrape %s: %s", citation_url, e)
            return None

    def scrape_all(
        self,
        topic: str = "",
        institution: str = "",
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        max_results: int = 200,
    ) -> list[Thesis]:
        """Search and scrape full metadata for matching theses."""
        search_results = self.search(topic, institution, year_from, year_to, max_results)
        theses = []

        for i, result in enumerate(search_results, 1):
            logger.info(
                "Scraping %d/%d: %s", i, len(search_results), result["accession_number"]
            )
            thesis = self.scrape_metadata(result["citation_url"])
            if thesis:
                theses.append(thesis)

        logger.info("Successfully scraped %d/%d theses", len(theses), len(search_results))
        return theses

    def close(self):
        self.http.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
