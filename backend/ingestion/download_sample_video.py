from pathlib import Path
import httpx
import re
import time

URL = (
    "https://myportal.tsxtrust.com/msvcgateway/api/watchVideo"
    "?folder=englishvideos"
    "&filename=A+Simple+Guide+to+Settling+a+Probated+Canadian+Estate.mp4"
)

DEST = Path("knowledge_base/videos/01_probated_canadian_estate.mp4")
DEST.parent.mkdir(parents=True, exist_ok=True)

with httpx.Client(
    follow_redirects=True,
    timeout=httpx.Timeout(60.0, connect=30.0),
    headers={"User-Agent": "Mozilla/5.0"}
) as client:

    for attempt in range(1, 6):
        offset = DEST.stat().st_size if DEST.exists() else 0
        print(f"Attempt {attempt}: resuming at byte {offset:,}")

        request_headers = {"Range": f"bytes={offset}-"} if offset else {}

        try:
            with client.stream("GET", URL, headers=request_headers) as response:
                response.raise_for_status()

                if offset and response.status_code == 200:
                    offset = 0

                content_range = response.headers.get("content-range")
                total = None

                if content_range:
                    match = re.search(r"bytes\s+(\d+)-(\d+)/(\d+)", content_range)
                    if match:
                        start, end, total = map(int, match.groups())
                        if start != offset:
                            raise RuntimeError("Unexpected range start.")

                with DEST.open("ab" if offset else "wb") as file:
                    for chunk in response.iter_bytes(256 * 1024):
                        if chunk:
                            file.write(chunk)

            actual = DEST.stat().st_size

            if total is not None and actual != total:
                raise RuntimeError(f"Incomplete: {actual:,} of {total:,} bytes")

            print(f"\nDownload complete: {actual:,} bytes")
            print(f"File: {DEST.resolve()}")
            break

        except Exception as exc:
            print(f"Interrupted: {exc}")
            if attempt == 5:
                raise
            time.sleep(2)
