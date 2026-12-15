"""Turn one job detail page into a RawJob, whatever site it came from.

Order of trust: the page's JSON-LD JobPosting, then meta tags, then heuristics on
the visible text. Site adapters pass in what they know from the URL.
"""

from __future__ import annotations

import re

from crawler.models import RawJob, SourceId
from crawler.normalize.fields import titleize_slug
from crawler.sources.base import (
    abroad_flag, visa_flag, job_posting_ld, ld_fields, main_text, meta_content, posted_date,
    salary_snippet, soup_of,
)

FACTS_CHARS = 800

_JP_SNIPPET = re.compile(
    r"(no japanese[^.]{0,40}|japanese\s*:?\s*not required|japanese[^.]{0,60}|\bN[1-5]\b[^.]{0,20}|日本語[^。]{0,30})", re.I,
)
_REMOTE_SNIPPET = re.compile(r"((fully|partial(ly)?|full|no|hybrid)[\s-]remote[^.]{0,40}|remote[^.]{0,40}|on-?site[^.]{0,20})", re.I)


def split_title_company(og_title: str | None) -> tuple[str | None, str | None]:
    """'DevOps Engineer at ExaWizards | Japan Dev' -> ('DevOps Engineer', 'ExaWizards')."""
    if not og_title:
        return None, None
    t = re.split(r"\s[|–—]\s", og_title)[0].strip()
    m = re.match(r"(.+?)\s+(?:at|@)\s+(.+)$", t)
    return (m.group(1).strip(), m.group(2).strip()) if m else (t, None)


def parse_detail(
    source: SourceId,
    url: str,
    html: str,
    company_slug: str | None,
    tags: list[str] | None = None,
) -> RawJob | None:
    soup = soup_of(html)
    ld = job_posting_ld(soup)
    fields = ld_fields(ld) if ld else {}

    og_title, og_company = split_title_company(meta_content(soup, "og:title"))
    h1 = soup.find("h1")
    h1_text = h1.get_text(" ", strip=True) if h1 else None

    text = main_text(soup)
    title = fields.get("title") or h1_text or og_title
    company = fields.get("company") or og_company or (titleize_slug(company_slug) if company_slug else None)
    if not title or not company:
        return None

    # Boards show the key facts (salary, Japanese, remote) near the top of the page;
    # the description further down often mentions "Japanese is a plus" and the like.
    facts = text[:FACTS_CHARS]
    jp = _JP_SNIPPET.search(facts) or _JP_SNIPPET.search(text)
    remote = _REMOTE_SNIPPET.search(facts) or _REMOTE_SNIPPET.search(text)
    description = fields.get("text") or text

    return RawJob(
        source=source,
        url=url,
        title=title,
        company=company,
        company_slug=company_slug,
        logo_url=fields.get("logo_url"),
        city=fields.get("city"),
        salary_text=fields.get("salary_text") or salary_snippet(facts) or salary_snippet(text),
        japanese_text=jp.group(0) if jp else None,
        remote_text=fields.get("remote_text") or (remote.group(0) if remote else None),
        apply_from_abroad=abroad_flag(facts) if abroad_flag(facts) is not None else abroad_flag(text),
        visa_support=visa_flag(facts, text),
        tags=tags or [],
        posted_at=fields.get("posted_at") or posted_date(text),
        text=description[:8000],
    )
