"""Synthetic pages: they pin the parser's behaviour, not any site's real markup.
Real samples from the daily run (SAVE_SAMPLES) should be added here as fixtures."""

from crawler.sources.base import find_links
from crawler.sources.generic import parse_detail, split_title_company

LD_PAGE = """<html><head>
<meta property="og:title" content="Ignored at Nowhere">
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"JobPosting","title":"Senior Backend Engineer",
 "hiringOrganization":{"@type":"Organization","name":"Sakura Pay","logo":"https://x/logo.png"},
 "baseSalary":{"@type":"MonetaryAmount","currency":"JPY","value":{"@type":"QuantitativeValue","minValue":9000000,"maxValue":13000000,"unitText":"YEAR"}},
 "jobLocation":{"@type":"Place","address":{"addressLocality":"Tokyo"}},
 "datePosted":"2026-12-13",
 "description":"<p>Go, AWS. No Japanese required.</p>"}
</script></head><body><main><h1>Senior Backend Engineer</h1><p>Apply from abroad. Partially remote.</p></main></body></html>"""

TEXT_PAGE = """<html><head><meta property="og:title" content="DevOps Engineer at ExaWizards | Japan Dev"></head>
<body><nav>¥99M nav noise</nav><main><h1>DevOps Engineer</h1>
<p>Tokyo · Full-time · Partial remote, once a week in office</p>
<p>Salary: ¥7M ~ ¥10M</p><p>Japanese: Business level (N2)</p>
<p>Applications from anywhere are accepted. Posted December 14, 2026</p>
<p>EKS, Terraform, ArgoCD</p></main></body></html>"""


def test_json_ld_wins():
    job = parse_detail("tokyodev", "https://t/companies/sakura-pay/jobs/x", LD_PAGE, "sakura-pay")
    assert job.title == "Senior Backend Engineer"
    assert job.company == "Sakura Pay"
    assert job.city == "Tokyo"
    assert job.salary_text.startswith("¥9000000")
    assert str(job.posted_at) == "2026-12-13"
    assert job.apply_from_abroad is True
    assert "No Japanese required" in job.text


def test_text_heuristics_without_json_ld():
    job = parse_detail("japandev", "https://j/jobs/exawizards/x", TEXT_PAGE, "exawizards")
    assert (job.title, job.company) == ("DevOps Engineer", "ExaWizards")
    assert job.salary_text == "¥7M ~ ¥10M"
    assert "N2" in job.japanese_text
    assert job.remote_text.lower().startswith("partial remote")
    assert job.apply_from_abroad is True
    assert str(job.posted_at) == "2026-12-14"


def test_split_title_company():
    assert split_title_company("ML Engineer at Telexistence | Japan Dev") == ("ML Engineer", "Telexistence")
    assert split_title_company("Just a title") == ("Just a title", None)


def test_find_links_matches_pattern_and_dedupes():
    html = '<a href="/companies/a/jobs/x">1</a><a href="/companies/a/jobs/x?ref=1">2</a><a href="/about">3</a>'
    assert find_links(html, "https://www.tokyodev.com", r"^/companies/[^/]+/jobs/[^/]+$") == [
        "https://www.tokyodev.com/companies/a/jobs/x"]


from pathlib import Path

from crawler.merge import normalize
from datetime import date

FIXTURES = Path(__file__).parent / "fixtures"


def test_real_tokyodev_page():
    html = (FIXTURES / "tokyodev_job.html").read_text()
    raw = parse_detail("tokyodev", "https://www.tokyodev.com/companies/scoville/jobs/x", html, "scoville")
    job = normalize(raw, date(2026, 12, 14))
    assert (job.title, job.company) == ("Experienced Ruby on Rails Engineer", "Scoville")
    assert (job.salaryMin, job.salaryMax) == (9_000_000, 13_000_000)
    assert job.japanese == "N2"  # "Business Japanese" in the header, not the "Japanese lessons" perk
    assert job.remote == "full"
    assert job.applyFromAbroad is True
    assert job.city == "Tokyo"
    assert job.category == "backend"
    assert "Ruby" in job.tech and "Rails" in job.tech


def test_real_japandev_page():
    html = (FIXTURES / "japandev_job.html").read_text()
    from crawler.sources.sites import japandev_tags
    raw = parse_detail("japandev", "https://japan-dev.com/jobs/ai-robot-association/x", html, "ai-robot-association",
                       tags=japandev_tags(html))
    job = normalize(raw, date(2026, 12, 14))
    assert job.company == "AI Robot Association"
    assert (job.salaryMin, job.salaryMax) == (6_000_000, 20_000_000)
    assert job.japanese == "none"
    assert job.remote == "partial"
    assert job.applyFromAbroad is True
    assert job.category == "ml"
    assert "SQL" in raw.tags
    assert {"AWS", "PyTorch"} <= set(job.tech)


def test_visa_support_from_real_pages():
    for name, slug in (("tokyodev_job.html", "scoville"), ("japandev_job.html", "ai-robot-association")):
        raw = parse_detail("tokyodev", "https://x/y", (FIXTURES / name).read_text(), slug)
        assert raw.visa_support is True, name


def test_visa_flag_rules():
    from crawler.sources.base import visa_flag
    assert visa_flag("Japan residents only", "We are unable to sponsor visas.") is False
    assert visa_flag("", "Candidates must already hold a valid work visa.") is False
    assert visa_flag("", "We provide visa support and relocation assistance.") is True
    assert visa_flag("", "Nothing about it") is None


def test_japan_dev_residents_only_wording():
    """Wording from a real Japan Dev 'Residents Only' posting (2026-12-15)."""
    from crawler.sources.base import abroad_flag
    text = ("Residents Only Blockchain Engineer Remote OK - Anywhere in Japan Conditions 8M or more /yr "
            "Apply from Japan Only No relocation to Japan (No visa sponsorship from overseas) "
            "You must live in Japan to apply for this job. Applications from overseas are not accepted. "
            "This job does not support relocation or visa sponsorship for overseas candidates.")
    assert abroad_flag(text) is False
    from crawler.sources.base import visa_flag
    assert visa_flag(text, "") is False
