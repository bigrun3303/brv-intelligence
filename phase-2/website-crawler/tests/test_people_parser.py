import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from people_parser import extract_people, role_match_score


def test_extract_people_from_team_cards_with_source_and_snippet():
    html = """
    <html><body>
      <section class="team">
        <div class="member">
          <h3>Maria Santos</h3>
          <p>Procurement Manager</p>
          <a href="/team/maria-santos">Profile</a>
        </div>
        <div class="member">
          <h3>Ahmed Al-Farsi</h3>
          <p>Supply Chain Director</p>
        </div>
      </section>
    </body></html>
    """

    people = extract_people(html, source_url="https://example.com/team")

    assert people == [
        {
            "name": "Maria Santos",
            "title": "Procurement Manager",
            "sourceUrl": "https://example.com/team",
            "snippet": "Maria Santos Procurement Manager Profile",
            "roleMatch": 1.0,
        },
        {
            "name": "Ahmed Al-Farsi",
            "title": "Supply Chain Director",
            "sourceUrl": "https://example.com/team",
            "snippet": "Ahmed Al-Farsi Supply Chain Director",
            "roleMatch": 1.0,
        },
    ]


def test_extract_people_from_news_sentences():
    html = """
    <article>
      <p>Our import manager John Lee attended the Dubai steel exhibition.</p>
      <p>Contact our sales team for catalog requests.</p>
    </article>
    """

    people = extract_people(html, source_url="https://example.com/news")

    assert people == [
        {
            "name": "John Lee",
            "title": "Import Manager",
            "sourceUrl": "https://example.com/news",
            "snippet": "Our import manager John Lee attended the Dubai steel exhibition.",
            "roleMatch": 1.0,
        }
    ]


def test_extract_people_deduplicates_by_name_and_title():
    html = """
    <div><h3>Maria Santos</h3><p>Procurement Manager</p></div>
    <div><h3>Maria Santos</h3><p>Procurement Manager</p></div>
    """

    people = extract_people(html, source_url="https://example.com/about")

    assert len(people) == 1
    assert people[0]["name"] == "Maria Santos"


def test_role_match_score_uses_region_keywords():
    assert role_match_score("Gerente de Compras", regions=["latin_america"]) == 1.0
    assert role_match_score("Marketing Assistant", regions=["latin_america"]) == 0.0


def test_region_keywords_are_loaded_from_config_file():
    assert role_match_score("Comprador Internacional", regions=["latin_america"]) == 1.0
