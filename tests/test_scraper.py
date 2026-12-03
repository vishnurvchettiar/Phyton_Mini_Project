"""Tests for BeautifulSoup scrapers and fallback parsing (Member 4)."""

from scraper.agri_info_scraper import SAMPLE_ADVISORY_HTML, parse_advisories_html
from scraper.price_scraper import SAMPLE_MARKET_HTML, parse_market_html


def test_bs4_market_and_advisory_parsers():
    prices = parse_market_html(SAMPLE_MARKET_HTML, source_label="unit-test")
    assert len(prices) == 5
    assert prices[0]["crop_code"] == "RIC-101"
    assert prices[0]["price_per_quintal"] > 0

    advisories = parse_advisories_html(SAMPLE_ADVISORY_HTML)
    assert len(advisories) == 4
    assert all("title" in item and "summary" in item for item in advisories)
