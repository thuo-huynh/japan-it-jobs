"""Daily entry point: crawl every source, merge with yesterday, write data/*.json.

    uv run python -m crawler.run                 # all sources
    uv run python -m crawler.run --only tokyodev  # one source (others keep their data)
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pydantic import TypeAdapter

from crawler.merge import build_companies, merge
from crawler.models import HistoryPoint, Job, Meta, RawJob, SourceId, SourceStatus
from crawler.sources.sites import ADAPTERS

log = logging.getLogger("crawler")

DATA = Path(os.environ.get("DATA_DIR", "data"))
JST = timezone(timedelta(hours=9))
HISTORY_DAYS = 90
# A source returning far fewer postings than yesterday is more likely broken than
# a market crash: treat it as failed so its jobs are not mass-closed.
MIN_RATIO = 0.3

_jobs_adapter = TypeAdapter(list[Job])


def load_previous() -> tuple[list[Job], Meta | None]:
    jobs_file, meta_file = DATA / "jobs.json", DATA / "meta.json"
    jobs = _jobs_adapter.validate_json(jobs_file.read_text()) if jobs_file.exists() else []
    meta = Meta.model_validate_json(meta_file.read_text()) if meta_file.exists() else None
    return jobs, meta


def write_json(name: str, payload: object) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=False, default=str)
    (DATA / name).write_text(text + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", action="append", choices=list(ADAPTERS))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    now = datetime.now(JST)
    today = now.date()
    previous, prev_meta = load_previous()
    prev_status = {s.id: s for s in prev_meta.sources} if prev_meta else {}
    prev_counts: dict[str, int] = {}
    for job in previous:
        if job.status == "open":
            for link in job.sources:
                prev_counts[link.source] = prev_counts.get(link.source, 0) + 1

    crawled: dict[SourceId, list[RawJob] | None] = {}
    statuses: list[SourceStatus] = []
    for source, adapter in ADAPTERS.items():
        old = prev_status.get(source)
        if args.only and source not in args.only:
            crawled[source] = None
            if old:
                statuses.append(old)
            continue
        error: str | None = None
        raws: list[RawJob] | None
        try:
            raws = adapter()
            expected = prev_counts.get(source, 0)
            if not raws:
                raise RuntimeError("no postings found")
            if expected >= 10 and len(raws) < expected * MIN_RATIO:
                raise RuntimeError(f"only {len(raws)} postings vs {expected} yesterday")
        except Exception as exc:  # noqa: BLE001 - one broken site must not stop the others
            log.exception("%s failed", source)
            raws, error = None, f"{type(exc).__name__}: {exc}"[:300]
        crawled[source] = raws
        statuses.append(SourceStatus(
            id=source,
            ok=raws is not None,
            lastRun=today,
            lastSuccess=today if raws is not None else (old.lastSuccess if old else None),
            jobCount=len(raws) if raws is not None else prev_counts.get(source, 0),
            consecutiveFailures=0 if raws is not None else (old.consecutiveFailures + 1 if old else 1),
            error=error,
        ))

    if all(r is None for r in crawled.values()) and not args.only:
        log.error("every source failed; leaving data untouched")
        return 1

    jobs = merge(previous, crawled, today)
    companies = build_companies(jobs)

    open_jobs = [j for j in jobs if j.status == "open"]
    history = [h for h in (prev_meta.history if prev_meta else []) if h.date != today]
    history.append(HistoryPoint(
        date=today,
        open=len(open_jobs),
        new=sum(1 for j in open_jobs if j.firstSeen == today),
        closed=sum(1 for j in jobs if j.closedAt == today),
    ))
    history = sorted(history, key=lambda h: h.date)[-HISTORY_DAYS:]

    write_json("jobs.json", [j.model_dump(mode="json") for j in jobs])
    write_json("companies.json", [c.model_dump(mode="json") for c in companies])
    write_json("meta.json", Meta(
        updatedAt=now.isoformat(timespec="minutes"),
        sources=statuses,
        history=history,
    ).model_dump(mode="json"))

    log.info("open=%d new=%d closed today=%d companies=%d",
             history[-1].open, history[-1].new, history[-1].closed, len(companies))
    for s in statuses:
        log.info("source %s ok=%s jobs=%d failures=%d %s", s.id, s.ok, s.jobCount, s.consecutiveFailures, s.error or "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
