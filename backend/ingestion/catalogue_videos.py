import json
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = "https://myportal.tsxtrust.com/?lang=en"
OUTPUT = Path("knowledge_base/processed")
OUTPUT.mkdir(parents=True, exist_ok=True)

catalogue = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)

    for index in range(13):
        page = browser.new_page(locale="en-CA")

        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2500)

        page.get_by_role("button", name="Watch Tutorials").click()
        page.wait_for_timeout(1500)

        buttons = page.locator("button.watch-button")
        count = buttons.count()

        if index >= count:
            print(f"Skipping index {index}: only {count} videos found.")
            page.close()
            continue

        buttons.nth(index).click()

        try:
            page.locator("video").wait_for(state="attached", timeout=15000)
            page.wait_for_function(
                "() => document.querySelector('video')?.readyState >= 1",
                timeout=20000
            )

            video = page.locator("video").evaluate("""
                v => ({
                    title: v.getAttribute("aria-label"),
                    url: v.currentSrc || v.src,
                    duration_seconds: v.duration
                })
            """)

            video["index"] = index
            catalogue.append(video)

            print(
                f"{index + 1:02d}. {video['title']} "
                f"({video['duration_seconds']:.1f}s)"
            )

        except Exception as e:
            print(f"Video {index + 1}: inspection failed: {e}")

        page.close()

    browser.close()

path = OUTPUT / "video_catalogue.json"
path.write_text(json.dumps(catalogue, indent=2), encoding="utf-8")

print(f"\nCatalogue saved: {path.resolve()}")
print(f"Videos discovered: {len(catalogue)}")
print(
    "Total duration:",
    round(sum(v["duration_seconds"] for v in catalogue) / 60, 1),
    "minutes"
)
