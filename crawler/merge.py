"""Turn today's raw postings plus yesterday's jobs into today's job list."""

from __future__ import annotations

import hashlib
from datetime import date, timedelta

from crawler.models import Company, Job, RawJob, SourceId, SourceLink
from crawler.normalize.fields import (
    classify, clean_company, find_city, normalize_city, normalize_title, parse_remote, slugify,
)
from crawler.normalize.japanese import parse_japanese
from crawler.normalize.salary import parse_salary
from crawler.normalize.tech import extract_tech

CLOSED_RETENTION_DAYS = 90


def job_key(company_slug: str, title: str) -> str:
    return hashlib.sha1(f"{company_slug}|{normalize_title(title)}".encode()).hexdigest()[:12]


def normalize(raw: RawJob, today: date) -> Job:
    company = clean_company(raw.company) or raw.company
    slug = slugify(company)
    lo, hi = parse_salary(raw.salary_text)
    tech = extract_tech(raw.tags, raw.title, raw.text)
    return Job(
        id=job_key(slug, raw.title),
        title=raw.title.strip(),
        company=company,
        companySlug=slug,
        category=classify(raw.title, raw.tags, tech),
        tech=tech,
        japanese=parse_japanese(raw.japanese_text, " ".join(raw.tags), raw.text[:4000]),
        salaryMin=lo,
        salaryMax=hi,
        remote=parse_remote(raw.remote_text),
        applyFromAbroad=raw.apply_from_abroad,
        visaSupport=raw.visa_support,
        city=normalize_city(raw.city) or find_city(raw.title, raw.text[:2000]),
        sources=[SourceLink(source=raw.source, url=raw.url)],
        postedAt=raw.posted_at,
        firstSeen=today,
        lastSeen=today,
    )


def _combine(a: Job, b: Job) -> Job:
    """Same opening seen twice (two sites, or twice on one site): keep the richer fields."""
    data = a.model_dump()
    for field, value in b.model_dump().items():
        if data.get(field) in (None, "unknown", "other", []) and value not in (None, []):
            data[field] = value
    links = {(s.source, s.url): s for s in a.sources + b.sources}
    data["sources"] = sorted(links.values(), key=lambda s: (s.source, s.url))
    data["tech"] = list(dict.fromkeys(a.tech + b.tech))[:8]
    if a.postedAt and b.postedAt:
        data["postedAt"] = min(a.postedAt, b.postedAt)
    return Job.model_validate(data)


def merge(
    previous: list[Job],
    crawled: dict[SourceId, list[RawJob] | None],
    today: date,
) -> list[Job]:
    """`crawled[source] is None` means that source failed today: its jobs stay as they were.

    A job is closed only when every source that listed it ran fine and no longer lists it.
    """
    failed = {s for s, raws in crawled.items() if raws is None}

    fresh: dict[str, Job] = {}
    for raws in crawled.values():
        for raw in raws or []:
            job = normalize(raw, today)
            fresh[job.id] = _combine(fresh[job.id], job) if job.id in fresh else job

    result: dict[str, Job] = {}
    for old in previous:
        new = fresh.pop(old.id, None)
        if new is not None:
            kept = new.model_copy(update={"firstSeen": old.firstSeen, "status": "open", "closedAt": None})
            # Links from a source that failed today are still valid.
            stale_links = [s for s in old.sources if s.source in failed]
            if stale_links:
                kept = _combine(kept, old.model_copy(update={"sources": stale_links}))
                kept = kept.model_copy(update={"firstSeen": old.firstSeen, "lastSeen": today})
            result[old.id] = kept
        elif old.status == "open" and any(s.source in failed for s in old.sources):
            result[old.id] = old  # cannot tell; keep as is
        elif old.status == "open":
            result[old.id] = old.model_copy(update={"status": "closed", "closedAt": today})
        elif old.closedAt and today - old.closedAt <= timedelta(days=CLOSED_RETENTION_DAYS):
            result[old.id] = old
    result.update(fresh)

    return sorted(result.values(), key=lambda j: (j.status != "open", -j.firstSeen.toordinal(), j.company, j.title))


def build_companies(jobs: list[Job], logos: dict[str, str] | None = None) -> list[Company]:
    logos = logos or {}
    by_slug: dict[str, list[Job]] = {}
    for job in jobs:
        if job.status == "open":
            by_slug.setdefault(job.companySlug, []).append(job)
    companies = []
    for slug, js in by_slug.items():
        salaried = [j for j in js if j.salaryMin is not None]
        tech_count: dict[str, int] = {}
        for j in js:
            for t in j.tech:
                tech_count[t] = tech_count.get(t, 0) + 1
        companies.append(Company(
            slug=slug,
            name=js[0].company,
            logoUrl=logos.get(slug),
            openJobs=len(js),
            categories=list(dict.fromkeys(j.category for j in js)),
            tech=sorted(tech_count, key=lambda t: -tech_count[t])[:6],
            cities=sorted({j.city for j in js if j.city}),
            salaryMin=min((j.salaryMin for j in salaried), default=None),
            salaryMax=max((j.salaryMax or j.salaryMin for j in salaried), default=None),
        ))
    return sorted(companies, key=lambda c: (-c.openJobs, c.name.lower()))
