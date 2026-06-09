import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"
REGISTRY = BASE / "registry"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def minimal_context():
    brv_context = load_module("brv_context")
    lead = {
        "leadId": 101,
        "companyName": "ABC Building Materials LLC",
        "website": "https://www.abcsteel.com/about",
        "country": "UAE",
        "productContext": "GI Coil / Rebar",
    }
    return brv_context.create_company_research_context(lead)


def test_create_company_research_context_from_minimal_lead():
    context = minimal_context()

    assert context["schemaVersion"] == "BRV0.1.0"
    assert context["leadId"] == 101
    assert context["contextId"].startswith("ctx_")
    assert context["runId"].startswith("run_")
    assert context["company"]["name"] == "ABC Building Materials LLC"
    assert context["company"]["website"] == "https://www.abcsteel.com/about"
    assert context["company"]["domain"] == "abcsteel.com"
    assert context["company"]["country"] == "UAE"
    assert context["businessContext"]["productContext"] == "GI Coil / Rebar"
    assert context["policy"]["allowLoginRequiredTools"] is False
    assert context["policy"]["allowPaidApis"] is False
    assert context["policy"]["allowStealthBrowser"] is False
    assert context["runtime"]["mode"] == "PHASE1_FIXTURE"


def test_normalize_domain_strips_scheme_www_and_path():
    brv_context = load_module("brv_context")

    assert brv_context.normalize_domain("https://abcsteel.com/about") == "abcsteel.com"
    assert brv_context.normalize_domain("http://www.abcsteel.com") == "abcsteel.com"
    assert brv_context.normalize_domain("abcsteel.com/contact") == "abcsteel.com"
    assert brv_context.normalize_domain("WWW.ABCSTEEL.COM/Contact") == "abcsteel.com"


def test_create_company_research_context_rejects_empty_identity():
    brv_context = load_module("brv_context")
    lead = {"leadId": 102}

    try:
        brv_context.create_company_research_context(lead)
    except ValueError as exc:
        assert "CONTEXT_INVALID" in str(exc)
    else:
        raise AssertionError("expected CONTEXT_INVALID ValueError")


def test_builds_website_builtin_input_view():
    brv_registry = load_module("brv_registry")
    context = minimal_context()
    entry = brv_registry.load_registry_entry(REGISTRY / "website_builtin.yaml")

    view = brv_registry.build_tool_input_view(context, entry)

    assert view["viewName"] == "WebsiteBuiltinInputView"
    assert view["toolName"] == "website_builtin"
    assert view["contextId"] == context["contextId"]
    assert view["runId"] == context["runId"]
    assert view["fields"]["website"] == "https://www.abcsteel.com/about"
    assert view["fields"]["domain"] == "abcsteel.com"


def test_builds_emailfinder_input_view():
    brv_registry = load_module("brv_registry")
    context = minimal_context()
    entry = brv_registry.load_registry_entry(REGISTRY / "emailfinder.yaml")

    view = brv_registry.build_tool_input_view(context, entry)

    assert view["viewName"] == "EmailFinderInputView"
    assert view["toolName"] == "emailfinder"
    assert view["fields"]["domain"] == "abcsteel.com"


def test_builds_crosslinked_input_view():
    brv_registry = load_module("brv_registry")
    context = minimal_context()
    entry = brv_registry.load_registry_entry(REGISTRY / "crosslinked.yaml")

    view = brv_registry.build_tool_input_view(context, entry)

    assert view["viewName"] == "CrossLinkedInputView"
    assert view["toolName"] == "crosslinked"
    assert view["fields"]["companyName"] == "ABC Building Materials LLC"
    assert view["fields"]["domain"] == "abcsteel.com"
    assert "procurement" in view["fields"]["targetRoleKeywords"]


def test_missing_required_tool_input_returns_missing_input_error():
    brv_registry = load_module("brv_registry")
    context = minimal_context()
    context["company"]["name"] = ""
    entry = brv_registry.load_registry_entry(REGISTRY / "crosslinked.yaml")

    try:
        brv_registry.build_tool_input_view(context, entry)
    except ValueError as exc:
        assert "MISSING_INPUT" in str(exc)
        assert "company.name" in str(exc)
    else:
        raise AssertionError("expected MISSING_INPUT ValueError")
