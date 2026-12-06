"""Market price HTML/table extractor using BeautifulSoup with robots.txt check and fallback."""

from datetime import UTC, datetime

from bs4 import BeautifulSoup

from scraper.base_scraper import fetch_url_text, read_cache, write_cache

# Permitted open sample HTML source fallback (also demonstrates BeautifulSoup table parsing)
SAMPLE_MARKET_HTML = """
<table id="mandi-prices">
  <thead>
    <tr><th>Crop Code</th><th>Crop</th><th>Market</th><th>State</th><th>Price (INR/Qtl)</th><th>Arrivals (T)</th></tr>
  </thead>
  <tbody>
    <tr><td>RIC-101</td><td>Paddy (Rice)</td><td>Thanjavur Mandi</td><td>Tamil Nadu</td><td>2340.00</td><td>145.5</td></tr>
    <tr><td>WHT-102</td><td>Wheat</td><td>Khanna Mandi</td><td>Punjab</td><td>2425.00</td><td>210.0</td></tr>
    <tr><td>MAIZ-103</td><td>Maize</td><td>Davangere APMC</td><td>Karnataka</td><td>2190.00</td><td>98.4</td></tr>
    <tr><td>SOYB-104</td><td>Soybean</td><td>Indore Mandi</td><td>Madhya Pradesh</td><td>4780.00</td><td>162.0</td></tr>
    <tr><td>ONIN-105</td><td>Onion</td><td>Lasalgaon APMC</td><td>Maharashtra</td><td>2650.00</td><td>310.0</td></tr>
  </tbody>
</table>
"""


def parse_market_html(html: str, source_label: str = "html-parser") -> list[dict]:
    """Parse crop price rows from an HTML table using BeautifulSoup."""
    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict] = []
    today = datetime.now(UTC).strftime("%Y-%m-%d")

    for idx, tr in enumerate(soup.select("table tbody tr"), start=1):
        cells = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(cells) < 6:
            continue
        try:
            rows.append(
                {
                    "price_id": f"PRC-{9000 + idx}",
                    "crop_code": cells[0].upper(),
                    "crop_name": cells[1],
                    "market_name": cells[2],
                    "state": cells[3],
                    "price_per_quintal": float(cells[4].replace(",", "")),
                    "arrivals_tonnes": float(cells[5].replace(",", "")),
                    "recorded_date": today,
                    "source": source_label,
                }
            )
        except ValueError:
            continue
    return rows


def _parse_market_html_with_errors(
    html: str, source_label: str
) -> tuple[list[dict], int]:
    """Parse rows and count malformed price rows for the caller's status message."""
    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict] = []
    invalid_rows = 0
    today = datetime.now(UTC).strftime("%Y-%m-%d")

    for idx, tr in enumerate(soup.select("table tbody tr"), start=1):
        cells = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(cells) < 6:
            invalid_rows += 1
            continue
        try:
            rows.append(
                {
                    "price_id": f"PRC-{9000 + idx}",
                    "crop_code": cells[0].upper(),
                    "crop_name": cells[1],
                    "market_name": cells[2],
                    "state": cells[3],
                    "price_per_quintal": float(cells[4].replace(",", "")),
                    "arrivals_tonnes": float(cells[5].replace(",", "")),
                    "recorded_date": today,
                    "source": source_label,
                }
            )
        except ValueError:
            invalid_rows += 1
    return rows, invalid_rows


def fetch_market_prices(
    source_url: str | None = None, force_refresh: bool = False
) -> dict:
    """Extract crop prices from a permitted webpage or fall back to cached/sample HTML."""
    if not force_refresh and not source_url:
        cached = read_cache("market_prices_web", ttl_minutes=180)
        if cached:
            return cached

    if source_url:
        html = fetch_url_text(source_url, check_robots=True)
        if html:
            parsed, invalid_rows = _parse_market_html_with_errors(html, source_url)
            if parsed:
                write_cache("market_prices_web", parsed, source=source_url)
                return {
                    "cached_at": datetime.now(UTC).isoformat(timespec="seconds"),
                    "source": source_url,
                    "data": parsed,
                    "invalid_rows": invalid_rows,
                    "fallback": False,
                }
            failure = "The source returned no usable price rows."
        else:
            failure = "The source could not be reached or is disallowed by robots.txt."
    else:
        failure = None

    fallback_rows = parse_market_html(
        SAMPLE_MARKET_HTML, source_label="bs4-sample-feed"
    )
    write_cache("market_prices_web", fallback_rows, source="bs4-sample-feed")
    return {
        "cached_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": "bs4-sample-feed",
        "data": fallback_rows,
        "fallback": bool(source_url),
        "message": failure,
        "invalid_rows": invalid_rows if source_url and html else 0,
    }
