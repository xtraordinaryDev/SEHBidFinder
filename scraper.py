"""Fetch raw listings text from each procurement source.

Each site is scraped according to its method (html, rss, playwright).
Failures are isolated per site so one broken source never kills the run.
"""

import logging

import feedparser
import requests
from bs4 import BeautifulSoup

from sites import SITES

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = 30

# Content area selectors tried in order; falls back to <body> text.
MAIN_CONTENT_SELECTORS = [
    "main",
    "#main-content",
    "#mainContent",
    "#content",
    ".main-content",
    ".page-content",
    ".content",
    "article",
]


def _clean_text(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style", "nav", "header", "footer", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def fetch_html(url: str) -> str:
    """Fetch a static page and return the main listings area text."""
    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    for selector in MAIN_CONTENT_SELECTORS:
        node = soup.select_one(selector)
        if node and len(node.get_text(strip=True)) > 100:
            return _clean_text(node)

    body = soup.body or soup
    return _clean_text(body)


def fetch_rss(url: str) -> str:
    """Try the CivicEngage RSS feed for a Bids.aspx page, fall back to HTML."""
    # CivicEngage exposes bid feeds at /RSSFeed.aspx?ModID=12&CID=All-0 on the
    # same host as the Bids.aspx page.
    base = url.rsplit("/", 1)[0]
    feed_url = f"{base}/RSSFeed.aspx?ModID=12&CID=All-0"

    try:
        resp = requests.get(feed_url, headers=HEADERS, timeout=TIMEOUT)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
        if feed.entries:
            parts = []
            for entry in feed.entries:
                title = entry.get("title", "")
                link = entry.get("link", "")
                summary = BeautifulSoup(
                    entry.get("summary", ""), "html.parser"
                ).get_text(separator=" ", strip=True)
                parts.append(f"{title}\n{link}\n{summary}")
            return "\n\n".join(parts)
        logger.info("RSS feed empty at %s, falling back to HTML", feed_url)
    except Exception as exc:
        logger.info("RSS fetch failed at %s (%s), falling back to HTML", feed_url, exc)

    return fetch_html(url)


def fetch_playwright(url: str) -> str:
    """Render a JavaScript-heavy page with headless chromium and grab its text."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(user_agent=USER_AGENT)
            page.goto(url, wait_until="networkidle", timeout=60_000)
            # Give late XHR-driven tables a moment to settle.
            page.wait_for_timeout(2_000)
            html = page.content()
        finally:
            browser.close()

    soup = BeautifulSoup(html, "html.parser")
    return _clean_text(soup.body or soup)


FETCHERS = {
    "html": fetch_html,
    "rss": fetch_rss,
    "playwright": fetch_playwright,
}


def scrape_all() -> dict:
    """Scrape every configured site.

    Returns {site_name: raw_text}. Sites that fail return an empty string.
    """
    results = {}
    for site in SITES:
        name, url, method = site["name"], site["url"], site["method"]
        logger.info("Scraping %s (%s) via %s", name, url, method)
        try:
            results[name] = FETCHERS[method](url)
        except Exception:
            logger.exception("Failed to scrape %s", name)
            results[name] = ""
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for site_name, text in scrape_all().items():
        print(f"\n===== {site_name} ({len(text)} chars) =====")
        print(text[:500])
