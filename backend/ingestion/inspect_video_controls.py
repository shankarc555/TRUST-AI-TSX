import json
from playwright.sync_api import sync_playwright

URL = "https://myportal.tsxtrust.com/?lang=en"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(locale="en-CA")
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3000)

    page.get_by_role("button", name="Watch Tutorials").click()
    page.wait_for_timeout(2000)

    print("\n===== VIDEO BUTTONS =====")
    buttons = page.get_by_role("button").evaluate_all("""
        els => els.map((e, i) => ({
            index: i,
            text: e.innerText.trim(),
            html: e.outerHTML.slice(0, 1500)
        }))
    """)
    print(json.dumps(buttons, indent=2))

    print("\n===== VIDEO-RELATED ELEMENTS =====")
    elements = page.locator(
        "[data-video], [data-src], [data-url], video, iframe"
    ).evaluate_all("""
        els => els.map(e => ({
            tag: e.tagName,
            html: e.outerHTML.slice(0, 2000)
        }))
    """)
    print(json.dumps(elements, indent=2))

    browser.close()
