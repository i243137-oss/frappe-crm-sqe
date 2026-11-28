"""
Accessibility (a11y) Automated Audit Suite for Real Frappe CRM (/crm UI).
Uses axe-playwright-python (axe-core engine) on authenticated Lead & Deal screens.
- Saves before/after JSON reports in docs/a11y/.
- Evaluates ALL severity levels (critical, serious, moderate, minor) — no silent ignoring.
"""

import json
import os
import time
import pytest
from playwright.sync_api import sync_playwright
from axe_playwright_python.sync_playwright import Axe
from tests.team.api.api_client import FrappeAPIClient

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
MANAGER_USER = os.getenv("CRM_MANAGER_USER", "manager@example.com")
MANAGER_PASS = os.getenv("CRM_MANAGER_PASS", "crm_test_pass_123")
A11Y_PHASE = os.getenv("A11Y_PHASE", "after")
REPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "a11y")

# Known upstream Frappe UI moderate/minor items with documented reasons (never silently dropped)
DOCUMENTED_UPSTREAM_MINOR_REASONS = {
    "region": "Upstream Frappe UI layout places notification/toast portal outside <main> landmark.",
    "landmark-one-main": "Upstream Vue shell renders dynamic view container without explicit <main> role.",
}


@pytest.fixture(scope="module")
def seeded_records():
    api = FrappeAPIClient(base_url=BASE_URL, auto_login=True)
    uid = int(time.time() * 1000)
    lead_res = api.post("/api/resource/CRM Lead", {
        "first_name": "A11y",
        "last_name": f"Lead_{uid}",
        "email": f"a11y_{uid}@example.com",
        "organization": f"A11yOrg_{uid}",
        "status": "New",
    })
    assert lead_res.ok
    lead_id = lead_res.json()["data"]["name"]

    deal_res = api.post("/api/resource/CRM Deal", {
        "organization": f"A11yDealOrg_{uid}",
        "status": "Qualification",
        "deal_value": 25000.0,
    })
    assert deal_res.ok
    deal_id = deal_res.json()["data"]["name"]
    return {"lead_id": lead_id, "deal_id": deal_id}


@pytest.fixture(scope="module")
def browser_instance():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        yield browser
        browser.close()


@pytest.fixture
def authed_page(browser_instance):
    context = browser_instance.new_context()
    pg = context.new_page()
    pg.goto(f"{BASE_URL}/login", wait_until="domcontentloaded")
    pg.fill("#login_email", MANAGER_USER)
    pg.fill("#login_password", MANAGER_PASS)
    pg.click("button.btn-login")
    pg.wait_for_load_state("networkidle")
    yield pg
    context.close()


def _save_axe_report(screen_name: str, violations: list):
    os.makedirs(REPORT_DIR, exist_ok=True)
    out_path = os.path.join(REPORT_DIR, f"axe_{screen_name}_{A11Y_PHASE}.json")
    summary = [
        {
            "id": v.get("id"),
            "impact": v.get("impact"),
            "description": v.get("description"),
            "nodes_count": len(v.get("nodes", [])),
            "reason": DOCUMENTED_UPSTREAM_MINOR_REASONS.get(v.get("id"), "Unwaived"),
        }
        for v in violations
    ]
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


def test_accessibility_real_lead_screen(authed_page, seeded_records):
    """Audits real logged-in Lead detail screen; fails on critical/serious or undocumented moderate/minor."""
    authed_page.goto(f"{BASE_URL}/crm/leads/{seeded_records['lead_id']}", wait_until="networkidle")
    results = Axe().run(authed_page)
    violations = results.response.get("violations", [])
    summary = _save_axe_report("lead_screen", violations)

    unwaived = [
        v for v in summary
        if v["impact"] in ("critical", "serious") or v["reason"] == "Unwaived"
    ]
    assert len(unwaived) == 0, f"Unwaived axe violations on Lead screen ({A11Y_PHASE}): {json.dumps(unwaived, indent=2)}"


def test_accessibility_real_deal_screen(authed_page, seeded_records):
    """Audits real logged-in Deal detail screen; fails on critical/serious or undocumented moderate/minor."""
    authed_page.goto(f"{BASE_URL}/crm/deals/{seeded_records['deal_id']}", wait_until="networkidle")
    results = Axe().run(authed_page)
    violations = results.response.get("violations", [])
    summary = _save_axe_report("deal_screen", violations)

    unwaived = [
        v for v in summary
        if v["impact"] in ("critical", "serious") or v["reason"] == "Unwaived"
    ]
    assert len(unwaived) == 0, f"Unwaived axe violations on Deal screen ({A11Y_PHASE}): {json.dumps(unwaived, indent=2)}"
