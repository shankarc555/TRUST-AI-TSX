from playwright.sync_api import sync_playwright

URL = "https://myportal.tsxtrust.com/?lang=en"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(locale="en-CA")
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(5000)

    print("\n===== INTERACTIVE ELEMENTS =====")

    elements = page.locator(
        "button, [role='button'], a, input, select"
    ).evaluate_all("""
        els => els.map(el => ({
            tag: el.tagName,
            text: (el.innerText || el.value || "").trim(),
            href: el.href || null,
            role: el.getAttribute("role"),
            ariaLabel: el.getAttribute("aria-label"),
            type: el.getAttribute("type")
        }))
    """)

    for element in elements:
        print(element)

    browser.close()
