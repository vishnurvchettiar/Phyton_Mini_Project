"""Polite scraping utilities: robots.txt verification, SSRF guards, HTTP session, and JSON caching."""

import ipaddress
import json
import socket
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

import config

USER_AGENT = "SmartAgriMiniProjectBot/1.0 (+educational-academic-project)"


_NAT64_PREFIX = ipaddress.IPv6Network("64:ff9b::/96")


def _is_disallowed_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip_obj, ipaddress.IPv6Address):
        if ip_obj.ipv4_mapped is not None:
            return _is_disallowed_ip(ip_obj.ipv4_mapped)
        if ip_obj in _NAT64_PREFIX:
            embedded_v4 = ipaddress.IPv4Address(int(ip_obj) & 0xFFFFFFFF)
            return _is_disallowed_ip(embedded_v4)
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def is_safe_public_url(url: str) -> bool:
    """Validate HTTP(S) URL and block loopback, private, and cloud-metadata targets."""
    try:
        parsed = urlparse(str(url).strip())
    except ValueError:
        return False
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        return False
    host = parsed.hostname.strip().lower().rstrip(".")
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".local", ".internal")):
        return False

    try:
        ip_literal = ipaddress.ip_address(host)
        return not _is_disallowed_ip(ip_literal)
    except ValueError:
        pass

    try:
        addr_info = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return True

    for item in addr_info:
        raw_ip = item[4][0].split("%")[0]
        try:
            if _is_disallowed_ip(ipaddress.ip_address(raw_ip)):
                return False
        except ValueError:
            return False
    return True


def is_allowed_by_robots(
    url: str, user_agent: str = USER_AGENT, timeout: int = 5
) -> bool:
    """Check robots.txt for the target URL before sending automated HTTP requests."""
    if not is_safe_public_url(url):
        return False
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        resp = requests.get(
            robots_url,
            headers={"User-Agent": user_agent},
            timeout=timeout,
            allow_redirects=False,
        )
        if resp.status_code == 200:
            rp.parse(resp.text.splitlines())
            return rp.can_fetch(user_agent, url)
        # No robots.txt (404) implies crawling is not disallowed; 403/5xx should fail safe.
        return resp.status_code == 404
    except requests.RequestException:
        return False


def fetch_url_text(url: str, timeout: int = 8, check_robots: bool = True) -> str | None:
    """Fetch raw text/HTML from a permitted public URL; returns None on block or network error."""
    if not is_safe_public_url(url):
        return None
    if check_robots and not is_allowed_by_robots(url, timeout=timeout):
        return None
    try:
        resp = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            allow_redirects=False,
        )
        resp.raise_for_status()
        return resp.text
    except requests.RequestException:
        return None


def read_cache(cache_name: str, ttl_minutes: int = 180) -> dict | None:
    """Return cached JSON payload if present and within TTL."""
    cache_path: Path = config.SCRAPER_CACHE_DIR / f"{cache_name}.json"
    if not cache_path.exists():
        return None
    try:
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
        cached_at = datetime.fromisoformat(payload["cached_at"])
        if datetime.now(UTC) - cached_at <= timedelta(minutes=ttl_minutes):
            return payload
    except (OSError, KeyError, ValueError, json.JSONDecodeError):
        return None
    return None


def write_cache(cache_name: str, data: object, source: str) -> Path:
    """Persist scraped results to local JSON cache for offline / cloud fallback."""
    cache_path: Path = config.SCRAPER_CACHE_DIR / f"{cache_name}.json"
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "cached_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": source,
        "data": data,
    }
    cache_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return cache_path
