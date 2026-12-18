import json
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = "https://myportal.tsxtrust.com/?lang=en"
OUTPUT = Path("knowledge_base/processed")
OUTPUT.mkdir(parents=True, exist_ok=True)

requests = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(locale="en-CA")

    page.on("request", lambda r: requests.append({
        "method": r.method,
        "url": r.url,
        "type": r.resource_type
    }) if r.resource_type in ["xhr", "fetch", "document", "media"] else None)

    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3000)

    page.get_by_role("button", name="Watch Tutorials").click()
    page.wait_for_timeout(2000)

    print("Opening first Canadian estate video...")
    page.locator("button.watch-button").first.click()
    page.wait_for_timeout(6000)

    print("\n===== PAGE TEXT =====")
    text = page.locator("body").inner_text()
    print(text[:6000])

    print("\n===== IFRAMES =====")
    frames = page.locator("iframe").evaluate_all("""
        els => els.map(e => ({
            src: e.src,
            title: e.title,
            html: e.outerHTML
        }))
    """)
    print(json.dumps(frames, indent=2))

    print("\n===== VIDEO ELEMENTS =====")
    videos = page.locator("video").evaluate_all("""
        els => els.map(e => ({
            src: e.src,
            poster: e.poster,
            html: e.outerHTML
        }))
    """)
    print(json.dumps(videos, indent=2))

    print("\n===== NETWORK REQUESTS =====")
    print(json.dumps(requests, indent=2))

    (OUTPUT / "first_video_text.txt").write_text(text, encoding="utf-8")
    (OUTPUT / "first_video_network.json").write_text(
        json.dumps(requests, indent=2), encoding="utf-8"
    )
    (OUTPUT / "first_video_elements.json").write_text(
        json.dumps({"iframes": frames, "videos": videos}, indent=2),
        encoding="utf-8"
    )

    page.screenshot(
        path=str(OUTPUT / "first_video_view.png"),
        full_page=True
    )

    browser.close()

print("\nVideo inspection completed.")
