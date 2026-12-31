"""G5: site + packaging + Action metadata tests (offline, static)."""

import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..")
DOCS = os.path.join(ROOT, "docs")

PAGES = ["index.html", "quickstart.html", "concepts.html", "cli.html", "bharat-pack.html"]


def test_all_pages_and_css_exist():
    for page in PAGES + ["style.css"]:
        assert os.path.exists(os.path.join(DOCS, page)), page


def test_internal_links_resolve():
    for page in PAGES:
        with open(os.path.join(DOCS, page), encoding="utf-8") as fh:
            html = fh.read()
        for ref in re.findall(r'(?:href|src)="([^"#]+?)"', html):
            if ref.startswith(("http://", "https://", "mailto:")):
                continue
            target = os.path.normpath(os.path.join(DOCS, ref))
            assert os.path.exists(target), f"{page} -> {ref}"


def test_no_external_assets():
    """Pages must render offline: stylesheets, scripts, images are local."""
    for page in PAGES:
        with open(os.path.join(DOCS, page), encoding="utf-8") as fh:
            html = fh.read()
        for tag in re.findall(r'<(?:link|script|img)[^>]+>', html):
            for attr in re.findall(r'(?:href|src)="([^"]+)"', tag):
                assert not attr.startswith(("http://", "https://")), f"{page}: {tag}"


def test_report_indexed():
    """Every docs/reports page must be linked from index.html (fails if unwired)."""
    reports = os.path.join(DOCS, "reports")
    assert os.path.isdir(reports)
    with open(os.path.join(DOCS, "index.html"), encoding="utf-8") as fh:
        index = fh.read()
    pages = sorted(f for f in os.listdir(reports) if f.endswith(".html"))
    assert pages
    for page in pages:
        assert f"reports/{page}" in index, page


def test_every_page_links_home_and_has_title():
    for page in PAGES:
        with open(os.path.join(DOCS, page), encoding="utf-8") as fh:
            html = fh.read()
        assert "<title>" in html and "</title>" in html
        assert 'href="index.html"' in html


def test_action_metadata_shape():
    assert not os.path.exists(os.path.join(ROOT, "action", "action.yml"))
    with open(os.path.join(ROOT, "action.yml"), encoding="utf-8") as fh:
        text = fh.read()
    for required in ["name:", "description:", "inputs:", "runs:", "suite:",
                     "fail-under:", "max-regression:", "upload-artifact"]:
        assert required in text, required
    from swapgate import __version__

    assert f"swapgate=={__version__}" in text
    assert "${GITHUB_ACTION_PATH}/.." not in text
    with open(os.path.join(ROOT, ".github", "workflows", "publish.yml"),
              encoding="utf-8") as fh:
        publish = fh.read()
    assert "tags: ['v*']" not in publish
    assert "v[0-9]+.[0-9]+.[0-9]+" in publish


def test_packaging_metadata_present():
    assert os.path.exists(os.path.join(ROOT, "LICENSE"))
    assert os.path.exists(os.path.join(ROOT, "README.md"))
    with open(os.path.join(ROOT, "pyproject.toml"), encoding="utf-8") as fh:
        text = fh.read()
    assert 'name = "swapgate"' in text
    assert "swapgate.cli:main" in text
    assert os.path.exists(os.path.join(ROOT, "packages", "swapgate-js", "package.json"))


def test_homepage_demo_and_font_assets_exist():
    """Homepage demo GIF + vendored fonts must exist and be wired (offline)."""
    gif = os.path.join(DOCS, "demo.gif")
    assert os.path.exists(gif), "docs/demo.gif missing (regenerate: docs/demo/make_demo.py)"
    with open(gif, "rb") as fh:
        assert fh.read(6) in (b"GIF89a", b"GIF87a")
    for weight in ("400", "600", "700"):
        path = os.path.join(DOCS, "fonts", f"ibm-plex-sans-{weight}.woff2")
        assert os.path.exists(path), path
    assert os.path.exists(os.path.join(DOCS, "fonts", "ibm-plex-mono-400.woff2"))
    with open(os.path.join(DOCS, "index.html"), encoding="utf-8") as fh:
        index = fh.read()
    assert 'src="demo.gif"' in index
    with open(os.path.join(DOCS, "style.css"), encoding="utf-8") as fh:
        css = fh.read()
    assert "fonts/ibm-plex-sans-400.woff2" in css


def test_funding_manifest_valid_shape_and_plan_doc():
    import json

    with open(os.path.join(ROOT, "funding.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    plan = data["funding"]["plans"][0]
    assert plan["status"] == "inactive"
    assert len(plan["description"]) <= 500
    assert "docs/funding-plan.md" in plan["description"]
    assert "FOSS United" not in plan["name"]
    assert "FOSS United" not in plan["description"]
    assert isinstance(plan.get("milestones"), list) and plan["milestones"]
    plan_doc = os.path.join(DOCS, "funding-plan.md")
    assert os.path.exists(plan_doc)
    with open(plan_doc, encoding="utf-8") as fh:
        text = fh.read()
    assert "SwapGate 1.0 funding plan" in text
    assert "FOSS United" not in text


def test_example_provenance_labels_are_honest():
    import json

    with open(os.path.join(ROOT, "examples", "ollama-swap", "suite.json"),
              encoding="utf-8") as fh:
        ollama = json.load(fh)
    assert ollama["metadata"]["approved"]["by"] == (
        "synthetic, AI-written, not reviewed by a person"
    )
    with open(os.path.join(ROOT, "examples", "sarvam-swap", "suite.json"),
              encoding="utf-8") as fh:
        sarvam = json.load(fh)
    assert sarvam["metadata"]["approved"]["by"] == "example-fixture (not human-reviewed)"
    with open(os.path.join(ROOT, "examples", "ollama-swap", "README.md"),
              encoding="utf-8") as fh:
        readme = fh.read()
    assert "hand-authored" not in readme and "hand-written" not in readme
    assert "synthetic, AI-written, not reviewed by a person" in readme
