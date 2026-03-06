"""Tests for metadata extraction (no network needed)."""

from dtic_downloader.scraper.metadata import extract_thesis_from_citation


SAMPLE_CITATION_HTML = """
<html>
<head><title>ADA999999 - DTIC</title></head>
<body>
<h1>Test Thesis Title on Military Strategy</h1>
<dl>
  <dt>Personal Author</dt>
  <dd>Doe, Jane A.; Smith, Bob C.</dd>
  <dt>Corporate Author</dt>
  <dd>Naval Postgraduate School</dd>
  <dt>Abstract</dt>
  <dd>This thesis examines military strategy in the Pacific theater.</dd>
  <dt>Report Date</dt>
  <dd>2023-06</dd>
  <dt>Descriptors</dt>
  <dd>military strategy; Pacific theater; naval operations</dd>
  <dt>Report Number</dt>
  <dd>NPS-NS-23-005</dd>
  <dt>Pages</dt>
  <dd>95</dd>
  <dt>Degree Type</dt>
  <dd>MS</dd>
</dl>
<a href="/sti/tr/pdf/ADA999999.pdf">Download PDF</a>
</body>
</html>
"""


def test_extract_thesis_from_citation():
    thesis = extract_thesis_from_citation(
        SAMPLE_CITATION_HTML,
        "https://apps.dtic.mil/sti/citations/ADA999999",
    )
    assert thesis is not None
    assert thesis.accession_number == "ADA999999"
    assert "Military Strategy" in thesis.title
    assert len(thesis.authors) == 2
    assert "Doe, Jane A." in thesis.authors
    assert thesis.corporate_author == "Naval Postgraduate School"
    assert "Pacific theater" in thesis.abstract
    assert thesis.date_published == "2023-06"
    assert len(thesis.descriptors) == 3
    assert thesis.pages == 95
    assert thesis.degree_type == "MS"
    assert thesis.pdf_url.endswith("ADA999999.pdf")


def test_extract_missing_fields():
    html = """
    <html><body>
    <h1>Minimal Thesis</h1>
    <dl><dt>Report Date</dt><dd>2020</dd></dl>
    </body></html>
    """
    thesis = extract_thesis_from_citation(
        html, "https://apps.dtic.mil/sti/citations/ADA111111"
    )
    assert thesis is not None
    assert thesis.accession_number == "ADA111111"
    assert thesis.title == "Minimal Thesis"
    assert thesis.authors == []
    assert thesis.pdf_url == ""


def test_extract_no_accession():
    html = "<html><body><h1>No ID</h1></body></html>"
    thesis = extract_thesis_from_citation(html, "https://example.com/random")
    assert thesis is None
