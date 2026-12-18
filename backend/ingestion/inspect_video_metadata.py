import json
from playwright.sync_api import sync_playwright

URL = "https://myportal.tsxtrust.com/?lang=en"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(locale="en-CA")

    responses = []

    page.on("response", lambda r: responses.append({
        "url": r.url,
        "status": r.status,
        "content_type": r.headers.get("content-type"),
        "content_length": r.headers.get("content-length")
    }) if "watchVideo" in r.url else None)

    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3000)

    page.get_by_role("button", name="Watch Tutorials").click()
    page.wait_for_timeout(1500)
    page.locator("button.watch-button").first.click()

    page.wait_for_timeout(5000)

    metadata = page.locator("video").evaluate("""
        v => ({
            currentSrc: v.currentSrc,
            duration: v.duration,
            readyState: v.readyState,
            textTracks: Array.from(v.textTracks).map(t => ({
                kind: t.kind,
                label: t.label,
                language: t.language,
                mode: t.mode
            })),
            tracks: Array.from(v.querySelectorAll("track")).map(t => ({
                src: t.src,
                kind: t.kind,
                label: t.label,
                language: t.srclang
            }))
        })
    """)

    print("\n===== VIDEO METADATA =====")
    print(json.dumps(metadata, indent=2))

    print("\n===== VIDEO RESPONSE =====")
    print(json.dumps(responses, indent=2))

    browser.close()
