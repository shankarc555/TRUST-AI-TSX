import json
import logging
import re
import time
from collections import deque
from pathlib import Path
from urllib.parse import urljoin, urlparse, urldefrag, parse_qsl, urlencode
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = PROJECT_ROOT / "knowledge_base" / "web"
PDF_DIR = PROJECT_ROOT / "knowledge_base" / "pdf"
OUTPUT_FILE = PROJECT_ROOT / "knowledge_base" / "processed" / "pages.jsonl"

START_URL = "https://myportal.tsxtrust.com/?lang=en"
MAX_PAGES = 50
DELAY_SECONDS = 0.5

USER_AGENT = "TSXTrustKnowledgeBot/0.1 (authorized content indexing)"

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def normalize_url(url):
    url, _ = urldefrag(url)
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        return None

    # Remove common tracking parameters but preserve functional parameters.
    params = [
        (k, v) for k, v in parse_qsl(parsed.query)
        if not k.lower().startswith("utm_")
        and k.lower() not in ("fbclid", "gclid")
    ]

    return parsed._replace(
        fragment="",
        query=urlencode(params),
    ).geturl()


def get_robots_policy(base_url):
    parsed = urlparse(base_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    parser = RobotFileParser()
    parser.set_url(robots_url)

    try:
        response = httpx.get(
            robots_url,
            headers={"User-Agent": USER_AGENT},
            timeout=15,
            follow_redirects=True,
        )

        if response.status_code == 200:
            parser.parse(response.text.splitlines())
        else:
            logger.warning("robots.txt returned HTTP %s", response.status_code)
            parser.parse(["User-agent: *", "Disallow: /"])

    except httpx.HTTPError as exc:
        logger.warning("Could not read robots.txt: %s", exc)
        parser.parse(["User-agent: *", "Disallow: /"])

    return parser


def extract_page(html, url):
    soup = BeautifulSoup(html, "lxml")

    for element in soup.select(
        "script, style, noscript, svg, nav, footer, header"
    ):
        element.decompose()

    title = soup.title.get_text(" ", strip=True) if soup.title else ""

    headings = [
        item.get_text(" ", strip=True)
        for item in soup.select("h1, h2, h3")
        if item.get_text(" ", strip=True)
    ]

    main = soup.find("main") or soup.find("article") or soup.body or soup

    content = main.get_text("\n", strip=True)
    content = re.sub(r"\n{3,}", "\n\n", content)

    links = []
    pdf_links = []

    for anchor in BeautifulSoup(html, "lxml").find_all("a", href=True):
        href = urljoin(url, anchor["href"])
        href = normalize_url(href)

        if not href:
            continue

        label = anchor.get_text(" ", strip=True)

        if urlparse(href).path.lower().endswith(".pdf"):
            pdf_links.append({
                "url": href,
                "label": label,
            })
        else:
            links.append(href)

    return {
        "url": url,
        "title": title,
        "headings": headings,
        "content": content,
        "links": sorted(set(links)),
        "pdf_links": pdf_links,
    }


def download_pdf(client, url, label):
    filename = Path(urlparse(url).path).name

    if not filename:
        filename = "document.pdf"

    filename = re.sub(r'[<>:"/\\|?*]', "_", filename)
    destination = PDF_DIR / filename

    try:
        response = client.get(url)
        response.raise_for_status()

        if not response.content.startswith(b"%PDF-"):
            logger.warning("Not a valid PDF: %s", url)
            return None

        destination.write_bytes(response.content)

        return {
            "url": url,
            "label": label,
            "filename": filename,
            "local_path": str(destination),
        }

    except httpx.HTTPError as exc:
        logger.warning("PDF download failed: %s - %s", url, exc)
        return None


def crawl():
    WEB_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    start = normalize_url(START_URL)
    base_host = urlparse(start).netloc

    robots = get_robots_policy(start)

    if not robots.can_fetch(USER_AGENT, start):
        logger.error("Robots policy does not allow crawling the start URL.")
        return

    queue = deque([start])
    visited = set()
    pages = []
    pdf_urls = {}

    headers = {"User-Agent": USER_AGENT}

    with httpx.Client(
        headers=headers,
        timeout=30,
        follow_redirects=True,
    ) as client:

        while queue and len(visited) < MAX_PAGES:
            url = queue.popleft()

            if url in visited:
                continue

            visited.add(url)

            if urlparse(url).netloc != base_host:
                continue

            if not robots.can_fetch(USER_AGENT, url):
                logger.info("Robots disallowed: %s", url)
                continue

            try:
                response = client.get(url)
                response.raise_for_status()

                content_type = response.headers.get("content-type", "").lower()

                if "text/html" not in content_type:
                    continue

                page = extract_page(response.text, str(response.url))

                if page["content"]:
                    pages.append(page)

                    logger.info(
                        "Extracted: %s | %s characters",
                        page["title"],
                        len(page["content"]),
                    )

                for pdf in page["pdf_links"]:
                    pdf_urls[pdf["url"]] = pdf

                for link in page["links"]:
                    if (
                        urlparse(link).netloc == base_host
                        and link not in visited
                        and link not in queue
                    ):
                        queue.append(link)

                time.sleep(DELAY_SECONDS)

            except httpx.HTTPError as exc:
                logger.warning("Page failed: %s - %s", url, exc)

    downloaded_pdfs = []

    with httpx.Client(
        headers=headers,
        timeout=60,
        follow_redirects=True,
    ) as client:

        for pdf in pdf_urls.values():
            result = download_pdf(client, pdf["url"], pdf["label"])

            if result:
                downloaded_pdfs.append(result)

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for page in pages:
            output.write(json.dumps(page, ensure_ascii=False) + "\n")

    report = {
        "start_url": START_URL,
        "pages_extracted": len(pages),
        "pdf_links_found": len(pdf_urls),
        "pdfs_downloaded": len(downloaded_pdfs),
        "pages_file": str(OUTPUT_FILE),
        "pdfs": downloaded_pdfs,
    }

    report_path = WEB_DIR / "crawl_report.json"
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    logger.info("Crawl completed.")
    logger.info("Pages extracted: %s", len(pages))
    logger.info("PDF links found: %s", len(pdf_urls))
    logger.info("PDFs downloaded: %s", len(downloaded_pdfs))
    logger.info("Report: %s", report_path)


if __name__ == "__main__":
    crawl()
