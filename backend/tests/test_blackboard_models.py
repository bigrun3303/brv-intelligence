"""Pydantic model contracts for Case + Evidence Blackboard."""


def test_blackboard_models_validate_minimal_payloads():
    from models import CaseOut, EntityCandidateOut, EvidenceOut

    case = CaseOut(
        id=1,
        case_id="case_abc123",
        domain="example.com",
        company_name="Example Co",
        region="middle_east",
        product_context="GI Coil",
        status="open",
    )
    assert case.case_id == "case_abc123"
    assert case.status == "open"

    candidate = EntityCandidateOut(
        id=1,
        case_id="case_abc123",
        candidate_id="cand_abc123",
        entity_type="PERSON",
        display_name="David Brown",
        normalized_key="person:example.com:david_brown",
        source_type="AUTOMATED",
        status="candidate",
        confidence=0.25,
    )
    assert candidate.entity_type == "PERSON"
    assert candidate.status == "candidate"

    evidence = EvidenceOut(
        id=1,
        case_id="case_abc123",
        candidate_id="cand_abc123",
        tool_name="website_crawler",
        evidence_type="PERSON_TITLE",
        source_url="https://example.com/team",
        snippet="David Brown, Procurement Manager",
        signal="title_match",
        polarity="supporting",
        confidence_delta=0.15,
        captured_at="2026-06-08T00:00:00Z",
    )
    assert evidence.tool_name == "website_crawler"
    assert evidence.polarity == "supporting"
