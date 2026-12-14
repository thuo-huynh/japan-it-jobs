from datetime import date, timedelta

from crawler.merge import build_companies, merge
from crawler.models import RawJob

D1, D2 = date(2026, 12, 14), date(2026, 12, 15)


def raw(source="tokyodev", title="Backend Engineer", company="Sakura Pay", **kw):
    return RawJob(source=source, url=f"https://{source}.example/{company}/{title}".replace(" ", "-"),
                  title=title, company=company, **kw)


def test_new_job_gets_first_and_last_seen_today():
    jobs = merge([], {"tokyodev": [raw(salary_text="¥9M ~ ¥13M")]}, D1)
    assert len(jobs) == 1
    j = jobs[0]
    assert (j.firstSeen, j.lastSeen, j.status) == (D1, D1, "open")
    assert (j.salaryMin, j.salaryMax) == (9_000_000, 13_000_000)


def test_same_job_on_two_sites_is_merged_with_both_links():
    jobs = merge([], {
        "tokyodev": [raw(title="Backend Engineer (Go)", salary_text=None)],
        "japandev": [raw(source="japandev", title="backend engineer", company="Sakura Pay Inc.", salary_text="¥8M - ¥12M")],
    }, D1)
    assert len(jobs) == 1
    assert {s.source for s in jobs[0].sources} == {"tokyodev", "japandev"}
    assert jobs[0].salaryMin == 8_000_000


def test_job_seen_again_keeps_first_seen():
    day1 = merge([], {"tokyodev": [raw()]}, D1)
    day2 = merge(day1, {"tokyodev": [raw()]}, D2)
    assert (day2[0].firstSeen, day2[0].lastSeen) == (D1, D2)


def test_job_missing_from_healthy_source_is_closed():
    day1 = merge([], {"tokyodev": [raw(), raw(title="Frontend Engineer")]}, D1)
    day2 = merge(day1, {"tokyodev": [raw()]}, D2)
    closed = [j for j in day2 if j.status == "closed"]
    assert [j.title for j in closed] == ["Frontend Engineer"]
    assert closed[0].closedAt == D2


def test_jobs_of_failed_source_are_kept_open():
    day1 = merge([], {"tokyodev": [raw()], "japandev": [raw(source="japandev", title="ML Engineer")]}, D1)
    day2 = merge(day1, {"tokyodev": [raw()], "japandev": None}, D2)
    assert all(j.status == "open" for j in day2)


def test_closed_jobs_are_dropped_after_90_days():
    day1 = merge([], {"tokyodev": [raw()]}, D1)
    closed = merge(day1, {"tokyodev": [raw(title="Other")]}, D2)
    later = merge(closed, {"tokyodev": [raw(title="Other")]}, D2 + timedelta(days=91))
    assert [j.title for j in later] == ["Other"]


def test_reopened_job_is_open_again():
    day1 = merge([], {"tokyodev": [raw()]}, D1)
    closed = merge(day1, {"tokyodev": [raw(title="Other")]}, D2)
    back = merge(closed, {"tokyodev": [raw(), raw(title="Other")]}, D2 + timedelta(days=3))
    job = next(j for j in back if j.title == "Backend Engineer")
    assert job.status == "open" and job.closedAt is None and job.firstSeen == D1


def test_build_companies_aggregates_open_jobs():
    jobs = merge([], {"tokyodev": [
        raw(salary_text="¥9M ~ ¥13M", city="Tokyo"),
        raw(title="SRE", salary_text="¥10M ~ ¥15M", city="Tokyo"),
        raw(title="QA", company="Hikari"),
    ]}, D1)
    companies = build_companies(jobs)
    assert companies[0].name == "Sakura Pay"
    assert companies[0].openJobs == 2
    assert (companies[0].salaryMin, companies[0].salaryMax) == (9_000_000, 15_000_000)
    assert companies[0].cities == ["Tokyo"]
