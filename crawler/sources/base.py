"""Polite HTTP fetching and generic parsing helpers shared by every adapter."""

from __future__ import annotations

import json
import logging
import os
import re
import time
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

log = logging.getLogger(__name__)

USER_AGENT = "Mozilla/5.0 (compatible; japan-it-jobs-bot/0.1; personal job dashboard)"
DELAY_SECONDS = float(os.environ.get("CRAWL_DELAY", "1.5"))
MAX_JOBS_PER_SOURCE = int(os.environ.get("MAX_JOBS_PER_SOURCE", "400"))
SAMPLES_DIR = Path(os.environ["SAVE_SAMPLES"]) if os.environ.get("SAVE_SAMPLES") else None


class Fetcher:
    """One HTTP client per source: respects robots.txt and waits between requests."""

    def __init__(self, base_url: str, name: str):
        self.base_url = base_url
        self.name = name
        self.client = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"},
            follow_redirects=True,
            timeout=30,
        )
        self.robots = RobotFileParser()
        self._last = 0.0
        self._samples = 0
        try:
            resp = self.client.get(urljoin(base_url, "/robots.txt"))
            self.robots.parse(resp.text.splitlines() if resp.status_code == 200 else [])
        except httpx.HTTPError:
            self.robots.parse([])

    def get(self, url: str, *, sample: bool = False) -> str | None:
        """Return the body, or None for a 404/410 (posting gone). Other errors raise."""
        if not self.robots.can_fetch(USER_AGENT, url):
            log.warning("robots.txt disallows %s", url)
            return None
        wait = DELAY_SECONDS - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        for attempt in range(3):
            self._last = time.monotonic()
            try:
                resp = self.client.get(url)
            except httpx.TransportError:
                if attempt == 2:
                    raise
                time.sleep(5 * (attempt + 1))
                continue
            if resp.status_code in (404, 410):
                return None
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(10 * (attempt + 1))
                continue
            resp.raise_for_status()
            if sample:
                self._save_sample(url, resp.text)
            return resp.text
        return None

    def _save_sample(self, url: str, body: str) -> None:
        if not SAMPLES_DIR or self._samples >= 3:
            return
        SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
        name = re.sub(r"[^a-zA-Z0-9]+", "_", urlparse(url).path).strip("_")[:80] or "index"
        (SAMPLES_DIR / f"{self.name}__{name}.html").write_text(body, encoding="utf-8")
        self._samples += 1

    def close(self) -> None:
        self.client.close()


def soup_of(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def find_links(html: str, base_url: str, pattern: str) -> list[str]:
    """Absolute, de-duplicated hrefs whose path matches `pattern`, in page order."""
    seen: dict[str, None] = {}
    for a in soup_of(html).find_all("a", href=True):
        url = urljoin(base_url, a["href"]).split("#")[0].split("?")[0]
        if re.search(pattern, urlparse(url).path):
            seen.setdefault(url.rstrip("/"), None)
    return list(seen)


def sitemap_urls(xml: str, pattern: str) -> list[str]:
    return [u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml) if re.search(pattern, urlparse(u).path)]


def job_posting_ld(soup: BeautifulSoup) -> dict | None:
    """The schema.org JobPosting many boards embed for Google Jobs, if any."""
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            item = stack.pop()
            if isinstance(item, dict):
                kind = item.get("@type")
                if kind == "JobPosting" or (isinstance(kind, list) and "JobPosting" in kind):
                    return item
                stack.extend(v for v in item.values() if isinstance(v, (dict, list)))
            elif isinstance(item, list):
                stack.extend(item)
    return None


def meta_content(soup: BeautifulSoup, prop: str) -> str | None:
    tag = soup.find("meta", attrs={"property": prop}) or soup.find("meta", attrs={"name": prop})
    return tag.get("content").strip() if tag and tag.get("content") else None


def main_text(soup: BeautifulSoup) -> str:
    """Visible text of the main content. A <header> inside <main> is kept: job
    boards put the key facts (salary, Japanese level, remote) there."""
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    for tag in root.find_all(["nav", "footer"]):
        tag.decompose()
    return re.sub(r"\s+", " ", root.get_text(" ", strip=True))


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%d %B %Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(value[: len(value)], fmt).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        return None


_SALARY_SNIPPET = re.compile(
    r"[¥￥]\s?\d[\d,.]*\s?(?:m|million|k|万)?(?:\s?(?:-|~|〜|–|to)\s?[¥￥]?\s?\d[\d,.]*\s?(?:m|million|k|万)?)?(?:\s?(?:/|per)\s?(?:month|year|yr))?",
    re.I,
)


def salary_snippet(text: str) -> str | None:
    m = _SALARY_SNIPPET.search(text)
    return m.group(0) if m else None


_POSTED = re.compile(r"posted(?:\s+on)?\s*:?\s*([A-Z][a-z]+ \d{1,2}, \d{4}|\d{4}-\d{2}-\d{2})", re.I)


def posted_date(text: str) -> date | None:
    m = _POSTED.search(text)
    return parse_date(m.group(1)) if m else None


def abroad_flag(text: str) -> bool | None:
    """Can someone living outside Japan apply? Negative wording is checked first:
    'Applications from overseas are not accepted' must not read as a yes."""
    t = text.lower()
    if re.search(
        r"residents only|apply from japan only|must (currently )?(live|reside) in japan"
        r"|applications? from (abroad|overseas) (are|is) not accepted"
        r"|only (candidates|applicants) (living|residing|based) in japan",
        t,
    ):
        return False
    if re.search(r"apply from (abroad|anywhere|overseas)|applications? from (abroad|anywhere|overseas)", t):
        return True
    return None


def ld_fields(ld: dict) -> dict:
    """Pull the fields we use out of a JobPosting object."""
    out: dict = {"title": ld.get("title")}
    org = ld.get("hiringOrganization") or {}
    if isinstance(org, dict):
        out["company"] = org.get("name")
        logo = org.get("logo")
        out["logo_url"] = logo.get("url") if isinstance(logo, dict) else logo
    salary = ld.get("baseSalary")
    if isinstance(salary, dict):
        value = salary.get("value") or {}
        unit = (value.get("unitText") if isinstance(value, dict) else None) or ""
        lo = value.get("minValue") if isinstance(value, dict) else value
        hi = value.get("maxValue") if isinstance(value, dict) else None
        if lo:
            suffix = " per month" if unit.upper() == "MONTH" else ""
            out["salary_text"] = f"¥{lo}" + (f" - ¥{hi}" if hi else "") + suffix
    loc = ld.get("jobLocation")
    locs = loc if isinstance(loc, list) else [loc] if loc else []
    for item in locs:
        addr = (item or {}).get("address") if isinstance(item, dict) else None
        if isinstance(addr, dict):
            out["city"] = addr.get("addressLocality") or addr.get("addressRegion")
            break
    if ld.get("jobLocationType") == "TELECOMMUTE":
        out["remote_text"] = "fully remote"
    out["posted_at"] = parse_date(ld.get("datePosted"))
    desc = ld.get("description") or ""
    out["text"] = re.sub(r"\s+", " ", soup_of(desc).get_text(" ", strip=True)) if desc else ""
    return {k: v for k, v in out.items() if v}


_VISA_NO = re.compile(
    r"no visa sponsorship|(not|unable to|cannot|can't|do not|don't) (provide |offer )?(visa )?sponsor"
    r"|must (already )?(have|hold) (a )?(valid )?(japanese )?(work )?visa|valid (japanese )?work visa (is )?required"
    r"|visa sponsorship (is )?not (available|provided|supported)|does not support relocation or visa",
    re.I,
)
_VISA_YES = re.compile(
    r"relocat(e|ion) to japan|visa sponsorship (is )?(available|provided|supported|offered)"
    r"|(we|will) (can )?sponsor (your |a |work )?visa|visa support|support (for )?(your )?visa|sponsor(ing)? visas"
    r"|certificate of eligibility",
    re.I,
)


def visa_flag(facts: str, text: str) -> bool | None:
    """Will the employer sponsor a work visa (COE) and help with the move?
    The facts block decides when it says so; otherwise the description."""
    for chunk in (facts, text):
        if _VISA_NO.search(chunk):
            return False
        if _VISA_YES.search(chunk):
            return True
    return None
