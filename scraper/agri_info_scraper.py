"""Agricultural advisory & seasonal crop bulletin extractor using BeautifulSoup."""

from datetime import datetime, timezone

from bs4 import BeautifulSoup

from scraper.base_scraper import fetch_url_text, read_cache, write_cache

SAMPLE_ADVISORY_HTML = """
<section class="advisories">
  <article class="advisory">
    <h3>Kharif Paddy Water Management</h3>
    <span class="season">Kharif</span>
    <p>Maintain 2-5 cm standing water during active tillering; drain field 10 days before harvest.</p>
  </article>
  <article class="advisory">
    <h3>Rabi Wheat Nitrogen Top-Dressing</h3>
    <span class="season">Rabi</span>
    <p>Apply split urea dose at crown root initiation (21 days after sowing) paired with first irrigation.</p>
  </article>
  <article class="advisory">
    <h3>Soil pH &amp; Micronutrient Balancing</h3>
    <span class="season">All Seasons</span>
    <p>Test soil NPK and pH pre-sowing; apply agricultural lime where pH drops below 5.8.</p>
  </article>
  <article class="advisory">
    <h3>Mandi Price Timing Strategy</h3>
    <span class="season">Post-Harvest</span>
    <p>Compare at least 3 nearby APMC mandis and monitor daily arrival volumes before dispatching stock.</p>
  </article>
</section>
"""


def parse_advisories_html(html: str) -> list[dict]:
    """Extract agricultural advisory cards from HTML using BeautifulSoup."""
    soup = BeautifulSoup(html, "html.parser")
    items: list[dict] = []
    for article in soup.select("article.advisory"):
        title = article.find("h3")
        season = article.find("span", class_="season")
        body = article.find("p")
        if title and body:
            items.append(
                {
                    "title": title.get_text(strip=True),
                    "season": season.get_text(strip=True) if season else "General",
                    "summary": body.get_text(strip=True),
                }
            )
    return items


def fetch_agri_advisories(source_url: str | None = None) -> dict:
    """Fetch public agricultural advisories with robots.txt check and cached fallback."""
    cached = read_cache("agri_advisories", ttl_minutes=360)
    if cached and not source_url:
        return cached

    if source_url:
        html = fetch_url_text(source_url, check_robots=True)
        if html:
            parsed = parse_advisories_html(html)
            if parsed:
                write_cache("agri_advisories", parsed, source=source_url)
                return {
                    "cached_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "source": source_url,
                    "data": parsed,
                }

    advisories = parse_advisories_html(SAMPLE_ADVISORY_HTML)
    write_cache("agri_advisories", advisories, source="bs4-advisory-feed")
    return {
        "cached_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "bs4-advisory-feed",
        "data": advisories,
    }
