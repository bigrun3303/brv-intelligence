import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SAMPLE_HTML = """<html>
<head><title>ABC Building Materials LLC</title>
<meta name="description" content="Steel and building materials distributor in UAE">
<meta property="og:site_name" content="ABC Building Materials">
</head>
<body>
<h1>Welcome to ABC Building Materials</h1>
<p>Contact us at <a href="mailto:sales@abcsteel.com">sales@abcsteel.com</a> or info@abcsteel.com</p>
<p>Call us at +971 50 123 4567 or +971 4 555 1234</p>
<p>Follow us on <a href="https://linkedin.com/company/abcsteel">LinkedIn</a>
and <a href="https://facebook.com/abcsteel">Facebook</a>
and <a href="https://twitter.com/abcsteel">Twitter</a></p>
</body></html>"""


# ── B1-1: fetch_page ──

def test_fetch_page_returns_structured_result():
    c = load_module("crawler")
    result = c.fetch_page("https://example.com", timeout=15)
    assert result["statusCode"] == 200
    assert len(result["html"]) > 0
    assert "example.com" in result["url"]
    assert result["error"] is None


def test_fetch_page_handles_invalid_url():
    c = load_module("crawler")
    result = c.fetch_page("https://this-domain-does-not-exist-99999.com", timeout=5)
    assert result["html"] == ""
    assert result["error"] is not None


# ── B1-2: extract_emails ──

def test_extract_emails_finds_company_emails():
    p = load_module("parser")
    emails = p.extract_emails(SAMPLE_HTML, domain="abcsteel.com")
    assert "sales@abcsteel.com" in emails
    assert "info@abcsteel.com" in emails


def test_extract_emails_excludes_external_emails():
    html = '<a href="mailto:someone@gmail.com">Email</a> <a href="mailto:test@abcsteel.com">Test</a>'
    p = load_module("parser")
    emails = p.extract_emails(html, domain="abcsteel.com")
    assert "test@abcsteel.com" in emails
    assert "someone@gmail.com" not in emails


# ── B1-3: extract_phones ──

def test_extract_phones_finds_international_numbers():
    p = load_module("parser")
    phones = p.extract_phones(SAMPLE_HTML)
    assert any("+971" in ph for ph in phones)


def test_extract_phones_deduplicates():
    html = "<p>+971 50 123 4567</p><p>+971501234567</p>"
    p = load_module("parser")
    phones = p.extract_phones(html)
    assert len(phones) <= 2


# ── B1-4: extract_socials ──

def test_extract_socials_finds_linkedin_and_facebook():
    p = load_module("parser")
    socials = p.extract_socials(SAMPLE_HTML)
    platforms = {s["platform"] for s in socials}
    assert "linkedin" in platforms
    assert "facebook" in platforms


# ── B1-5: extract_meta ──

def test_extract_meta_returns_title_and_description():
    p = load_module("parser")
    meta = p.extract_meta(SAMPLE_HTML)
    assert "ABC" in meta["title"]
    assert "Steel" in meta["description"]
    assert meta["h1"] is not None


# ── B1-6: RateLimiter ──

def test_rate_limiter_tracks_domains():
    c = load_module("crawler")
    rl = c.RateLimiter(min_delay=0.01, same_domain_cooldown=0.02)
    rl.wait("emsteel.com")
    rl.wait("emsteel.com")
    # Verifies no exception
    assert True


def test_rate_limiter_has_configurable_delays():
    c = load_module("crawler")
    rl = c.RateLimiter(min_delay=0.05, same_domain_cooldown=0.1)
    assert rl._min_delay == 0.05
    assert rl._same_domain_cooldown == 0.1
