"""One adapter per job board. Each returns every open posting it can find.

An adapter raises on failure; run.py turns that into a "stale" source and keeps
yesterday's data for it.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from urllib.parse import urlparse

from crawler.models import RawJob, SourceId
from crawler.sources.base import MAX_JOBS_PER_SOURCE, Fetcher, find_links, sitemap_urls
from crawler.sources.generic import parse_detail

log = logging.getLogger(__name__)


def _crawl_details(
    fetcher: Fetcher,
    source: SourceId,
    urls: list[str],
    company_slug_of: Callable[[str], str | None],
    tags_of: Callable[[str], list[str]] = lambda html: [],
) -> list[RawJob]:
    jobs: list[RawJob] = []
    for i, url in enumerate(urls[:MAX_JOBS_PER_SOURCE]):
        html = fetcher.get(url, sample=i < 2)
        if html is None:
            continue
        job = parse_detail(source, url, html, company_slug_of(url), tags_of(html))
        if job:
            jobs.append(job)
    log.info("%s: %d postings parsed from %d urls", source, len(jobs), min(len(urls), MAX_JOBS_PER_SOURCE))
    return jobs


# --- TokyoDev ---------------------------------------------------------------
# Listing: https://www.tokyodev.com/jobs (all jobs on one page)
# Detail:  /companies/<company>/jobs/<slug>

TOKYODEV = "https://www.tokyodev.com"
_TOKYODEV_JOB = r"^/companies/[^/]+/jobs/[^/]+$"


def crawl_tokyodev() -> list[RawJob]:
    f = Fetcher(TOKYODEV, "tokyodev")
    try:
        listing = f.get(f"{TOKYODEV}/jobs", sample=True)
        if not listing:
            raise RuntimeError("TokyoDev listing page unavailable")
        urls = find_links(listing, TOKYODEV, _TOKYODEV_JOB)
        if not urls:
            raise RuntimeError("TokyoDev listing had no job links (layout changed?)")
        return _crawl_details(f, "tokyodev", urls, lambda u: urlparse(u).path.split("/")[2])
    finally:
        f.close()


# --- Japan Dev --------------------------------------------------------------
# Listing pages are paginated client-side, so job URLs come from the sitemap,
# with the first listing page as a fallback.
# Detail: /jobs/<company>/<slug>

JAPANDEV = "https://japan-dev.com"
_JAPANDEV_JOB = r"^/jobs/[^/]+/[^/]+$"


def japandev_tags(html: str) -> list[str]:
    """Japan Dev links each posting to skill pages such as /sql-jobs-in-japan."""
    tags = []
    for slug in re.findall(r'href="/([a-z0-9-]+)-jobs-in-japan"', html):
        if slug not in ("engineering", "remote", "english"):
            tags.append(slug.replace("-", " ").upper() if len(slug) <= 3 else slug.replace("-", " ").title())
    return list(dict.fromkeys(tags))


def crawl_japandev() -> list[RawJob]:
    f = Fetcher(JAPANDEV, "japandev")
    try:
        urls: list[str] = []
        for path in ("/sitemap.xml", "/sitemap_index.xml"):
            xml = f.get(f"{JAPANDEV}{path}")
            if not xml:
                continue
            urls = sitemap_urls(xml, _JAPANDEV_JOB)
            if not urls:  # a sitemap index: follow child sitemaps that look job related
                for child in re.findall(r"<loc>\s*([^<\s]+\.xml)\s*</loc>", xml):
                    child_xml = f.get(child)
                    if child_xml:
                        urls += sitemap_urls(child_xml, _JAPANDEV_JOB)
            if urls:
                break
        if not urls:
            listing = f.get(f"{JAPANDEV}/jobs", sample=True)
            urls = find_links(listing or "", JAPANDEV, _JAPANDEV_JOB)
        if not urls:
            raise RuntimeError("Japan Dev: no job URLs in sitemap or listing")
        urls = list(dict.fromkeys(u.rstrip("/") for u in urls))
        return _crawl_details(f, "japandev", urls, lambda u: urlparse(u).path.split("/")[2], japandev_tags)
    finally:
        f.close()


# --- GaijinPot Jobs (IT) ----------------------------------------------------
# Listing: /job/index/lang/en/function/7000[/page/N]  (function 7000 = IT)
# Detail:  /job/view/.../job_id/<id>

GAIJINPOT = "https://jobs.gaijinpot.com"
_GAIJINPOT_JOB = r"/job/view/.*job_id/\d+"
GAIJINPOT_PAGES = 10


def crawl_gaijinpot() -> list[RawJob]:
    f = Fetcher(GAIJINPOT, "gaijinpot")
    try:
        ids: dict[str, None] = {}
        for page in range(1, GAIJINPOT_PAGES + 1):
            suffix = "" if page == 1 else f"/page/{page}"
            listing = f.get(f"{GAIJINPOT}/job/index/lang/en/function/7000{suffix}", sample=page == 1)
            if not listing:
                break
            found = [re.search(r"job_id/(\d+)", u).group(1) for u in find_links(listing, GAIJINPOT, _GAIJINPOT_JOB)]
            new = [i for i in found if i not in ids]
            if not new:
                break
            ids.update(dict.fromkeys(new))
        if not ids:
            raise RuntimeError("GaijinPot: no IT job links found")
        urls = [f"{GAIJINPOT}/job/view/lang/en/job_id/{i}" for i in ids]
        return _crawl_details(f, "gaijinpot", urls, lambda u: None)
    finally:
        f.close()


# GaijinPot is not registered: its site sits behind Akamai Bot Manager, which
# refuses automated clients (checked 2026-12-14). The adapter is kept for reference.
ADAPTERS: dict[SourceId, Callable[[], list[RawJob]]] = {
    "tokyodev": crawl_tokyodev,
    "japandev": crawl_japandev,
}
