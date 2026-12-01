"""Click through the real web app in a browser and save screenshots.

Needs: pip install playwright, Google Chrome, a seeded database and a running server.
"""

import argparse
import os
from pathlib import Path

from playwright.sync_api import ConsoleMessage, Page, expect, sync_playwright


def sign_in(page: Page, url: str, who: str, password: str) -> None:
    """Sign in with the keyboard only, as a check that it is possible."""
    page.goto(url)
    expect(page.get_by_label("Work email")).to_be_visible()
    page.keyboard.press("Tab")
    page.keyboard.type(f"{who}@acme.example")
    page.keyboard.press("Tab")
    page.keyboard.type(password)
    page.keyboard.press("Enter")
    expect(page.get_by_role("button", name="Sign out")).to_be_visible()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--shots", default="reports/screens")
    args = parser.parse_args()
    password = os.environ.get("DEMO_PASSWORD", "Demo-pass-123")
    shots = Path(args.shots)
    shots.mkdir(parents=True, exist_ok=True)
    problems: list[str] = []

    def note_policy_errors(message: ConsoleMessage) -> None:
        if "Content Security Policy" in message.text:
            problems.append(message.text)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")

        def new_page(width: int = 820) -> Page:
            """A separate browser context: its own cookies, like another person."""
            page = browser.new_context(viewport={"width": width, "height": 700}).new_page()
            page.on("pageerror", lambda e: problems.append(str(e)))
            page.on("console", note_policy_errors)
            return page

        page = new_page()
        page.goto(args.url)
        expect(page.get_by_label("Work email")).to_be_visible()
        page.screenshot(path=shots / "1-sign-in.png")
        sign_in(page, args.url, "asha", password)
        page.get_by_label("Your question").fill("How many days of annual leave do I get?")
        page.get_by_role("button", name="Ask", exact=True).last.click()
        expect(page.get_by_text("Leave Policy: Annual leave")).to_be_visible()
        page.screenshot(path=shots / "2-answer.png", full_page=True)
        page.get_by_role("button", name="Yes").click()
        expect(page.get_by_text("Thank you for the feedback.")).to_be_visible()
        page.get_by_label("Your question").fill("What is the vendor payment approval limit?")
        page.get_by_role("button", name="Ask", exact=True).last.click()
        expect(page.get_by_role("heading", name="Not found")).to_be_visible()
        page.screenshot(path=shots / "3-no-access.png", full_page=True)
        page.get_by_role("button", name="Helpdesk").click()
        page.get_by_label("What do you need?").fill(
            "Please raise a ticket, my laptop will not start"
        )
        page.get_by_role("button", name="Send").click()
        expect(page.get_by_role("button", name="Create ticket")).to_be_visible()
        page.screenshot(path=shots / "4-approval.png", full_page=True)
        page.get_by_role("button", name="Create ticket").click()
        expect(page.get_by_role("status")).to_contain_text("created")
        page.screenshot(path=shots / "5-ticket.png", full_page=True)
        page.get_by_role("button", name="My data").click()
        with page.expect_download() as download:
            page.get_by_role("button", name="Download my data").click()
        assert download.value.suggested_filename.endswith(".json")
        page.screenshot(path=shots / "6-my-data.png", full_page=True)

        admin = new_page()
        sign_in(admin, args.url, "admin", password)
        admin.get_by_role("button", name="Operations").click()
        expect(admin.get_by_text("chain intact")).to_be_visible()
        admin.screenshot(path=shots / "7-operations.png", full_page=True)

        phone = new_page(360)
        sign_in(phone, args.url, "asha", password)
        wider = phone.evaluate("document.documentElement.scrollWidth > innerWidth")
        if wider:
            problems.append("the page scrolls sideways on a 360 px screen")
        phone.screenshot(path=shots / "8-phone.png")
        browser.close()
    if problems:
        raise SystemExit("PROBLEMS:\n" + "\n".join(problems))
    print(f"All browser steps passed. Screenshots are in {shots}")


if __name__ == "__main__":
    main()
