"""Agricultural advisory & seasonal crop bulletin extractor using BeautifulSoup."""

from datetime import UTC, datetime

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
                    "cached_at": datetime.now(UTC).isoformat(timespec="seconds"),
                    "source": source_url,
                    "data": parsed,
                }

    advisories = parse_advisories_html(SAMPLE_ADVISORY_HTML)
    write_cache("agri_advisories", advisories, source="bs4-advisory-feed")
    return {
        "cached_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": "bs4-advisory-feed",
        "data": advisories,
    }


def build_dynamic_advisories(
    base_advisories: list[dict],
    weather_feed: dict | None = None,
    weather_analysis: dict | None = None,
    crop_recommendations: list[dict] | None = None,
) -> list[dict]:
    """Merge BS4 advisories with live weather alerts, soil pH/NPK diagnostics, and crop advice."""
    combined = [dict(item) for item in base_advisories]
    seen_titles = {item.get("title", "").lower() for item in combined}

    for alert in (weather_feed or {}).get("alerts", []):
        title = f"{alert['district']}: {alert['type']}"
        if title.lower() not in seen_titles:
            combined.append(
                {
                    "title": title,
                    "season": alert.get("level", "Live Weather"),
                    "summary": alert["recommendation"],
                }
            )
            seen_titles.add(title.lower())

    for dist in (weather_analysis or {}).get("by_district", []):
        status = dist.get("soil_status", "")
        if status in {"Acidic", "Alkaline"}:
            title = f"{dist['district']} Soil Correction ({status})"
            if title.lower() not in seen_titles:
                action = (
                    "apply agricultural lime before sowing to raise pH toward 6.5"
                    if status == "Acidic"
                    else "incorporate gypsum and organic compost to buffer high pH"
                )
                combined.append(
                    {
                        "title": title,
                        "season": "Soil Health",
                        "summary": (
                            f"Average soil pH in {dist['district']} is {dist['avg_soil_ph']} ({status}); {action}."
                        ),
                    }
                )
                seen_titles.add(title.lower())

    if crop_recommendations:
        top = crop_recommendations[0]
        title = f"Top Suitability Pick: {top['crop_name']} ({top['district']})"
        if title.lower() not in seen_titles:
            combined.append(
                {
                    "title": title,
                    "season": f"Score {top['suitability_score']}/100",
                    "summary": (
                        f"{top['crop_name']} scores {top['suitability_score']}/100 in {top['district']} "
                        f"({top['soil_diagnosis']}). {top['fertilizer_advice']}"
                    ),
                }
            )

    return combined
