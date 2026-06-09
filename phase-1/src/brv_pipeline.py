from __future__ import annotations

from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import brv_adapter
import brv_entities
import brv_persistence
import brv_scoring

RAW = BASE / "samples" / "raw_outputs"


def run_phase1_fixture_pipeline(context: dict, output_dir: Path | str) -> dict:
    run_id = context["runId"]

    website_output = brv_adapter.adapt_website_builtin(
        RAW / "website_builtin_success.json",
        run_id=run_id,
        node_id="website.discovery",
    )
    emailfinder_output = brv_adapter.adapt_emailfinder(
        RAW / "emailfinder_success.json",
        run_id=run_id,
        node_id="email.discovery_emailfinder",
    )
    crosslinked_output = brv_adapter.adapt_crosslinked(
        RAW / "crosslinked_success.json",
        run_id=run_id,
        node_id="people.crosslinked",
    )

    company_candidates = website_output["candidates"]["companies"]
    people_candidates = crosslinked_output["candidates"]["people"]
    contact_candidates = []
    contact_candidates.extend(website_output["candidates"]["contacts"])
    contact_candidates.extend(emailfinder_output["candidates"]["contacts"])

    companies = brv_entities.merge_companies(company_candidates)
    people = brv_entities.merge_people(people_candidates)
    contacts = brv_entities.merge_contacts(contact_candidates)
    resolved = {"companies": companies, "people": people, "contacts": contacts}

    company_domain = companies[0].get("domain", "") if companies else ""
    scores = {
        "companies": [brv_scoring.score_company(company) for company in companies],
        "people": [brv_scoring.score_person(person) for person in people],
        "contacts": [brv_scoring.score_contact(contact, company_domain=company_domain) for contact in contacts],
    }

    output_path = brv_persistence.write_phase1_results(
        run_id=run_id,
        resolved=resolved,
        scores=scores,
        output_dir=output_dir,
    )

    return {
        "status": "COMPLETED",
        "mode": "PHASE1_FIXTURE",
        "runId": run_id,
        "toolRuns": ["website_builtin", "emailfinder", "crosslinked"],
        "realToolsCalled": False,
        "leadsDbWritten": False,
        "outputPath": output_path,
    }
