import importlib.util, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"
sys.path.insert(0, str(SRC))


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SAMPLE_NEWS_HTML = """<html>
<head><title>EMSTEEL Appoints New Procurement Director</title></head>
<body>
<h1>EMSTEEL Appoints David Brown as Procurement Director</h1>
<p>EMSTEEL Group today announced the appointment of <strong>David Brown</strong> as Procurement Director.
Mr. Brown brings 20 years of experience in steel procurement.</p>
<p>The company also promoted <b>Sarah Ali</b> to Supply Chain Manager effective immediately.</p>
</body></html>"""


def test_filter_news_hosts():
    np = load_module("news_parser")
    hosts = [
        "emsteel.com", "blog.emsteel.com", "ar2024.emsteel.com",
        "news.emsteel.com", "media.emsteel.com", "www.emsteel.com",
        "press.emsteel.com", "sch.emsteel.com"
    ]
    result = np.filter_news_hosts(hosts)
    assert "news.emsteel.com" in result
    assert "media.emsteel.com" in result
    assert "press.emsteel.com" in result
    assert "blog.emsteel.com" in result
    assert len(result) == 4


def test_extract_people_from_news():
    np = load_module("news_parser")
    people = np.extract_people_from_news(SAMPLE_NEWS_HTML)
    assert len(people) == 2
    names = {p["name"] for p in people}
    assert "David Brown" in names
    assert "Sarah Ali" in names
    titles_text = " ".join(p["title"].lower() for p in people if p["title"])
    assert "procurement director" in titles_text or "supply chain manager" in titles_text


def test_extract_people_empty_when_no_names():
    np = load_module("news_parser")
    people = np.extract_people_from_news("<p>No people mentioned here.</p>")
    assert people == []


def test_news_scan_summary_returns_structured_result():
    np = load_module("news_parser")
    summary = np.news_scan_summary(
        hosts=["news.emsteel.com"],
        news_html_map={"news.emsteel.com": SAMPLE_NEWS_HTML}
    )
    assert summary["hostsScanned"] == 1
    assert summary["totalPeopleFound"] == 2
    assert summary["people"][0]["name"] == "David Brown"
