import base64
import json
import re
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright
from faster_whisper import WhisperModel

ROOT = Path(".")
CATALOGUE = ROOT / "knowledge_base/processed/video_catalogue.json"
VIDEO_DIR = ROOT / "knowledge_base/videos"
PROCESSED_DIR = ROOT / "knowledge_base/processed"
LOG = PROCESSED_DIR / "batch_transcription_log.json"

VIDEO_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))

def slugify(text):
    text = re.sub(r"[^a-zA-Z0-9]+", "_", text).strip("_").lower()
    return text[:75]

def download_video(client, url, destination):
    for attempt in range(1, 6):
        offset = destination.stat().st_size if destination.exists() else 0
        headers = {"Range": f"bytes={offset}-"} if offset else {}

        try:
            with client.stream("GET", url, headers=headers) as response:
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
                            raise RuntimeError("Unexpected download range")

                with destination.open("ab" if offset else "wb") as f:
                    for chunk in response.iter_bytes(256 * 1024):
                        f.write(chunk)

            actual = destination.stat().st_size
            if total is not None and actual != total:
                raise RuntimeError(f"Incomplete download: {actual}/{total}")

            if actual == 0:
                raise RuntimeError("Empty video download")

            print(f"Downloaded: {destination.name} ({actual:,} bytes)")
            return

        except Exception as exc:
            print(f"Download attempt {attempt} failed: {exc}")
            if attempt == 5:
                raise
            time.sleep(3)

def extract_audio(page, source, destination):
    print(f"Extracting audio: {source.name}")
    encoded = base64.b64encode(source.read_bytes()).decode("ascii")

    result = page.evaluate("""
        async (encoded) => {
            const binary = atob(encoded);
            const bytes = new Uint8Array(binary.length);
            for (let i = 0; i < binary.length; i++)
                bytes[i] = binary.charCodeAt(i);

            const context = new AudioContext({sampleRate: 48000});
            const audio = await context.decodeAudioData(bytes.buffer);
            await context.close();

            const input = audio.getChannelData(0);
            const inputRate = audio.sampleRate;
            const outputRate = 16000;
            const length = Math.floor(input.length * outputRate / inputRate);

            const buffer = new ArrayBuffer(44 + length * 2);
            const view = new DataView(buffer);

            const str = (offset, value) => {
                for (let i = 0; i < value.length; i++)
                    view.setUint8(offset + i, value.charCodeAt(i));
            };

            str(0, 'RIFF');
            view.setUint32(4, 36 + length * 2, true);
            str(8, 'WAVE');
            str(12, 'fmt ');
            view.setUint32(16, 16, true);
            view.setUint16(20, 1, true);
            view.setUint16(22, 1, true);
            view.setUint32(24, outputRate, true);
            view.setUint32(28, outputRate * 2, true);
            view.setUint16(32, 2, true);
            view.setUint16(34, 16, true);
            str(36, 'data');
            view.setUint32(40, length * 2, true);

            for (let i = 0; i < length; i++) {
                const pos = i * inputRate / outputRate;
                const left = Math.floor(pos);
                const fraction = pos - left;
                const a = input[left] || 0;
                const b = input[Math.min(left + 1, input.length - 1)] || 0;
                const sample = Math.max(-1, Math.min(1, a + (b-a)*fraction));
                view.setInt16(44+i*2,
                    sample < 0 ? sample*32768 : sample*32767, true);
            }

            const output = new Uint8Array(buffer);
            let binaryOutput = '';
            for (let i = 0; i < output.length; i += 32768)
                binaryOutput += String.fromCharCode(
                    ...output.subarray(i, Math.min(i+32768, output.length)));

            return {
                duration: audio.duration,
                wavBase64: btoa(binaryOutput)
            };
        }
    """, encoded)

    destination.write_bytes(base64.b64decode(result["wavBase64"]))
    print(f"Audio ready: {result['duration']:.1f} seconds")
    return result["duration"]

def save_log(status):
    LOG.write_text(json.dumps(status, indent=2), encoding="utf-8")

print("Loading Faster-Whisper base.en on CPU...")
model = WhisperModel("base.en", device="cpu", compute_type="int8")

status = {}
if LOG.exists():
    status = json.loads(LOG.read_text(encoding="utf-8"))

with httpx.Client(
    follow_redirects=True,
    timeout=httpx.Timeout(120.0, connect=30.0),
    headers={"User-Agent": "Mozilla/5.0"}
) as client:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            for item in catalogue:
                index = item["index"] + 1
                slug = slugify(item["title"])
                prefix = f"{index:02d}_{slug}"

                video = VIDEO_DIR / f"{prefix}.mp4"
                wav = PROCESSED_DIR / f"{prefix}.wav"
                transcript = PROCESSED_DIR / f"{prefix}_transcript.txt"

                if transcript.exists() and transcript.stat().st_size > 0:
                    print(f"\n[{index}/13] Already transcribed: {item['title']}")
                    status[str(index)] = "completed"
                    continue

                print(f"\n[{index}/13] {item['title']}")

                try:
                    if not video.exists() or video.stat().st_size == 0:
                        download_video(client, item["url"], video)

                    if not wav.exists() or wav.stat().st_size == 0:
                        extract_audio(page, video, wav)

                    print("Transcribing...")
                    segments, info = model.transcribe(
                        str(wav), beam_size=5, vad_filter=True
                    )

                    lines = []
                    for segment in segments:
                        line = f"[{segment.start:.2f}-{segment.end:.2f}] {segment.text.strip()}"
                        print(line)
                        lines.append(line)

                    if not lines:
                        raise RuntimeError("No speech detected in video")

                    transcript.write_text("\n".join(lines), encoding="utf-8")
                    status[str(index)] = "completed"
                    print(f"Saved transcript: {transcript.name}")

                except Exception as exc:
                    status[str(index)] = f"failed: {exc}"
                    print(f"FAILED: {exc}")

                save_log(status)

        finally:
            browser.close()

print("\nBatch processing finished.")
print(f"Progress log: {LOG}")
print(f"Transcripts: {PROCESSED_DIR.resolve()}")
