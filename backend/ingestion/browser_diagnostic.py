import json
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

URL = "https://myportal.tsxtrust.com/?lang=en"
OUTPUT = Path("knowledge_base/processed")
OUTPUT.mkdir(parents=True, exist_ok=True)

network_requests = []
failed_requests = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)

    page = browser.new_page(
        viewport={"width": 1440, "height": 1000},
        locale="en-CA"
    )

    page.on("request", lambda req: network_requests.append({
        "method": req.method,
        "url": req.url,
        "resource_type": req.resource_type
    }) if req.resource_type in ["xhr", "fetch", "document"] else None)

    page.on("requestfailed", lambda req: failed_requests.append({
        "url": req.url,
        "failure": req.failure
    }))

    print("\nOpening TSX Trust portal...")

    response = page.goto(
        URL,
        wait_until="domcontentloaded",
        timeout=60000
    )

    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        print("Network remained active; continuing with rendered page.")

    page.wait_for_timeout(5000)

    print("\n===== PAGE INFORMATION =====")
    print("HTTP status:", response.status if response else "No response")
    print("Final URL:", page.url)
    print("Title:", page.title())

    print("\n===== VISIBLE TEXT =====")
    text = page.locator("body").inner_text(timeout=15000)
    print(text[:6000] if text.strip() else "No visible text found.")

    print("\n===== LINKS =====")
    links = page.locator("a[href]").evaluate_all("""
        elements => elements.map(a => ({
            text: a.innerText.trim(),
            href: a.href
        }))
    """)

    for link in links:
        print(link)

    print("\n===== API / FETCH REQUESTS =====")
    for item in network_requests:
        print(item)

    print("\n===== FAILED REQUESTS =====")
    for item in failed_requests:
        print(item)

    (OUTPUT / "rendered_page.txt").write_text(text, encoding="utf-8")

    (OUTPUT / "browser_links.json").write_text(
        json.dumps(links, indent=2),
        encoding="utf-8"
    )

    (OUTPUT / "browser_network.json").write_text(
        json.dumps(network_requests, indent=2),
        encoding="utf-8"
    )

    (OUTPUT / "browser_failures.json").write_text(
        json.dumps(failed_requests, indent=2),
        encoding="utf-8"
    )

    page.screenshot(
        path=str(OUTPUT / "tsxtrust_homepage.png"),
        full_page=True
    )

    browser.close()

print("\nDiagnostic completed.")
print("Output directory:", OUTPUT.resolve())
