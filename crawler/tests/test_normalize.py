import pytest

from crawler.normalize.fields import classify, clean_company, normalize_city, normalize_title, parse_remote
from crawler.normalize.japanese import parse_japanese
from crawler.normalize.salary import parse_salary
from crawler.normalize.tech import extract_tech


@pytest.mark.parametrize("text,expected", [
    ("¥9M ~ ¥13M", (9_000_000, 13_000_000)),
    ("¥8M - ¥14M", (8_000_000, 14_000_000)),
    ("¥7M to ¥10M per year", (7_000_000, 10_000_000)),
    ("¥9 - 13M", (9_000_000, 13_000_000)),
    ("¥8.5M ~ ¥12.5M", (8_500_000, 12_500_000)),
    ("9,000,000 - 13,000,000 yen", (9_000_000, 13_000_000)),
    ("¥500K ~ ¥700K / month", (6_000_000, 8_400_000)),
    ("年収600万円〜900万円", (6_000_000, 9_000_000)),
    ("¥9000000 - ¥13000000", (9_000_000, 13_000_000)),
    ("¥10M", (10_000_000, 10_000_000)),
    ("Competitive", (None, None)),
    ("¥2,000 per hour", (None, None)),
    (None, (None, None)),
])
def test_parse_salary(text, expected):
    assert parse_salary(text) == expected


@pytest.mark.parametrize("texts,expected", [
    (("No Japanese required",), "none"),
    (("Business Japanese",), "N2"),
    (("Japanese Required",), "N2"),
    (("JLPT N1 or native",), "N1"),
    (("Conversational Japanese",), "N3"),
    (("Basic Japanese is a plus",), "basic"),
    ((None, "We use English internally"), "unknown"),
    (("No Japanese required", "N2 is a plus"), "none"),
])
def test_parse_japanese(texts, expected):
    assert parse_japanese(*texts) == expected


def test_extract_tech_maps_aliases_and_avoids_java_in_javascript():
    tech = extract_tech(["golang", "k8s"], "Backend Engineer (TypeScript)", "We use AWS and PostgreSQL. JavaScript too.")
    assert tech[:2] == ["Go", "Kubernetes"]  # tags come first
    assert "TypeScript" in tech
    assert "AWS" in tech and "PostgreSQL" in tech and "JavaScript" in tech
    assert "Java" not in tech


@pytest.mark.parametrize("title,tags,expected", [
    ("Senior Backend Engineer", [], "backend"),
    ("Engineering Manager, Payments", ["Backend"], "em"),
    ("Machine Learning Engineer", [], "ml"),
    ("Site Reliability Engineer", [], "devops"),
    ("iOS Engineer", [], "mobile"),
    ("Software Engineer", ["Frontend"], "frontend"),
    ("Product Designer", [], "product"),
])
def test_classify(title, tags, expected):
    assert classify(title, tags) == expected


@pytest.mark.parametrize("text,expected", [
    ("Fully remote", "full"),
    ("Partial remote", "partial"),
    ("Hybrid, 2 days a week in office", "partial"),
    ("No remote", "none"),
    (None, "unknown"),
])
def test_parse_remote(text, expected):
    assert parse_remote(text) == expected


def test_normalize_title_ignores_brackets_and_case():
    assert normalize_title("Senior Backend Engineer (Go) [Tokyo]") == normalize_title("senior backend engineer")
    assert normalize_title("Sr. Backend Engineer") == normalize_title("Senior Backend Engineer")


@pytest.mark.parametrize("text,expected", [
    ("Japanese: Not Required 👍 English: Business Level", "none"),
    ("Japanese: Business Level English: Not Required", "N2"),
])
def test_parse_japanese_japan_dev_labels(text, expected):
    assert parse_japanese(text) == expected


@pytest.mark.parametrize("title,tech,expected", [
    ("Senior Software Engineer", ["Go", "AWS"], "backend"),
    ("Software Engineer", ["React", "TypeScript"], "frontend"),
    ("Software Engineer", ["React", "Python"], "fullstack"),
    ("Robotics Simulation Engineer", ["Python"], "embedded"),
    ("Lead Product Designer (UI/UX)", [], "product"),
    ("MLOps Engineer", [], "ml"),
    ("HR Manager", [], "other"),
])
def test_classify_with_tech_fallback(title, tech, expected):
    assert classify(title, [], tech) == expected


@pytest.mark.parametrize("raw,expected", [
    ("Minato-ku", "Tokyo"), ("Minatoku", "Tokyo"), ("Chiyoda City", "Tokyo"), ("Bunkyo-ku, Tokyo", "Tokyo"),
    ("Musashino-shi", "Tokyo"), ("Remote", None), ("Other", None), ("Fukuoka", "Fukuoka"), (None, None),
])
def test_normalize_city(raw, expected):
    assert normalize_city(raw) == expected


def test_clean_company_drops_parenthetical():
    assert clean_company("AI Robot Association (AIRoA)") == "AI Robot Association"
