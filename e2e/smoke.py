"""End-to-end check against a running server with an empty database.

    python e2e/smoke.py http://127.0.0.1:8000 [screenshot-folder]

Expects an administrator admin@example.com / admin-password-1.
"""
import os
import sys

from playwright.sync_api import expect, sync_playwright

BASE = sys.argv[1]
SHOTS = sys.argv[2] if len(sys.argv) > 2 else None


PAGES: list = []


def shot(page, name):
    if SHOTS:
        page.screenshot(path=f"{SHOTS}/{name}.png")


def sign_in(browser, email, password, errors, **kwargs):
    page = browser.new_context(**kwargs).new_page()
    PAGES.append(page)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.goto(BASE)
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in", exact=True).click()
    expect(page.get_by_role("heading", name="Hello")).to_be_visible()
    return page


with sync_playwright() as p:
    # E2E_BROWSER can point at an already installed Chrome/Chromium.
    browser = p.chromium.launch(executable_path=os.getenv("E2E_BROWSER") or None)
    errors: list[str] = []
    admin = sign_in(browser, "admin@example.com", "admin-password-1", errors)
    admin.get_by_role("link", name="Users").click()
    for name, email, kind in (("Priya Manager", "pm@example.com", "manager"),
                              ("Ravi Engineer", "ravi@example.com", "engineer")):
        admin.get_by_role("button", name="Add user").click()
        admin.get_by_label("Name").fill(name)
        admin.get_by_label("Email").fill(email)
        admin.get_by_label("Temporary password").fill("temporary-pass-1")
        admin.get_by_label("Account type").select_option(kind)
        admin.get_by_role("button", name="Create account").click()
        expect(admin.get_by_text(email)).to_be_visible()

    pm = sign_in(browser, "pm@example.com", "temporary-pass-1", errors)
    pm.get_by_role("link", name="Projects").click()
    pm.get_by_role("button", name="New project").click()
    pm.get_by_label("Project code").fill("DEMO")
    pm.get_by_label("Name").fill("Demo control system upgrade")
    pm.get_by_label("Scope, goals").fill("Sample project: replace the control system in two phases.")
    pm.get_by_role("button", name="Create project").click()
    expect(pm.get_by_role("heading", name="DEMO")).to_be_visible()

    pm.get_by_role("link", name="Team").click()
    pm.get_by_label("Engineer's email").fill("ravi@example.com")
    pm.get_by_role("button", name="Create invite link").click()
    link = pm.get_by_label("Invite link").input_value()

    ravi = sign_in(browser, "ravi@example.com", "temporary-pass-1", errors)
    ravi.goto(link)
    ravi.get_by_role("button", name="Join project").click()
    expect(ravi.get_by_role("heading", name="DEMO")).to_be_visible()

    pm.reload()
    pm.get_by_role("link", name="Activities").click()
    for title, due, percent in (("Prepare I/O list", "2026-12-20", "40"), ("Review graphics", "2027-01-15", "0")):
        pm.get_by_role("button", name="Add activity").click()
        pm.get_by_label("Title").fill(title)
        pm.get_by_label("Owner").select_option(label="Ravi Engineer")
        pm.get_by_label("Due date").fill(due)
        pm.get_by_label("Progress (%)").fill(percent)
        pm.get_by_role("dialog").get_by_role("button", name="Add activity").click()
        expect(pm.get_by_role("button", name=title)).to_be_visible()
    shot(pm, "activities")

    # Two people edit the same activity: the second is warned, not overwritten.
    pm.get_by_role("button", name="Prepare I/O list").click()
    ravi.get_by_role("link", name="Activities").click()
    ravi.get_by_role("button", name="Prepare I/O list").click()
    expect(ravi.get_by_label("Title")).to_be_disabled()
    ravi.get_by_label("Progress (%)").fill("70")
    ravi.get_by_label("What changed").fill("Marshalling signals added")
    ravi.get_by_role("button", name="Save").click()
    expect(ravi.get_by_role("dialog")).to_have_count(0)
    pm.get_by_label("Priority").select_option("high")
    pm.get_by_role("button", name="Save").click()
    expect(pm.get_by_text("Someone else saved this first")).to_be_visible()
    pm.get_by_role("button", name="Keep my changes").click()
    expect(pm.get_by_label("Progress (%)")).to_have_value("70")
    pm.get_by_role("button", name="Save").click()
    expect(pm.get_by_role("dialog")).to_have_count(0)

    pm.get_by_role("button", name="Prepare I/O list").click()
    expect(pm.get_by_text("Version 3 (current)")).to_be_visible()
    shot(pm, "history")
    pm.get_by_role("button", name="Restore").last.click()
    expect(pm.get_by_role("dialog")).to_have_count(0)

    pm.get_by_role("link", name="Links").click()
    pm.get_by_role("button", name="Add link").click()
    pm.get_by_label("Title").fill("Code repository")
    pm.get_by_label("Address").fill("https://github.com/example/repo")
    pm.get_by_role("dialog").get_by_role("button", name="Add link").click()
    expect(pm.get_by_role("link", name="Code repository")).to_be_visible()

    ravi.get_by_role("link", name="My portal").click()
    ravi.get_by_role("button", name="Add item").click()
    ravi.get_by_label("Title").fill("Read the SIS training notes")
    ravi.get_by_role("dialog").get_by_role("button", name="Add item").click()
    expect(ravi.get_by_role("button", name="Read the SIS training notes")).to_be_visible()
    shot(ravi, "portal")
    ravi.set_viewport_size({"width": 390, "height": 844})
    shot(ravi, "portal-phone")
    assert ravi.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "phone layout overflows"
    # Company sign-in, when the test identity provider is configured.
    if os.getenv("E2E_SSO"):
        meera = browser.new_context().new_page()
        meera.on("pageerror", lambda e: errors.append(str(e)))
        meera.goto(f"{BASE}/projects")
        meera.get_by_role("button", name="Sign in with company account").click()
        expect(meera.get_by_role("heading", name="Projects")).to_be_visible()
        expect(meera.get_by_text("Meera SSO")).to_be_visible()
        assert not [c for c in meera.context.cookies() if "authjs.session-token" in c["name"]]
        meera.get_by_role("button", name="Sign out").click()
        expect(meera.get_by_role("button", name="Sign in", exact=True)).to_be_visible()

    assert not errors, errors
    browser.close()
print("End-to-end check passed")
