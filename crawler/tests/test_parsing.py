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
