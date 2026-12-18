import base64
import struct
from pathlib import Path
from playwright.sync_api import sync_playwright

source = Path("knowledge_base/videos/01_probated_canadian_estate.mp4")
destination = Path("knowledge_base/processed/01_probated_canadian_estate.wav")

if not source.exists():
    raise FileNotFoundError(source)

print("Reading MP4...")
encoded = base64.b64encode(source.read_bytes()).decode("ascii")

print("Decoding and resampling with Chromium...")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    result = page.evaluate("""
        async (encoded) => {
            const binary = atob(encoded);
            const bytes = new Uint8Array(binary.length);

            for (let i = 0; i < binary.length; i++) {
                bytes[i] = binary.charCodeAt(i);
            }

            const context = new AudioContext({sampleRate: 48000});
            const audio = await context.decodeAudioData(bytes.buffer);
            await context.close();

            const input = audio.getChannelData(0);
            const inputRate = audio.sampleRate;
            const outputRate = 16000;
            const outputLength = Math.floor(
                input.length * outputRate / inputRate
            );

            const wav = new ArrayBuffer(44 + outputLength * 2);
            const view = new DataView(wav);

            const writeString = (offset, text) => {
                for (let i = 0; i < text.length; i++) {
                    view.setUint8(offset + i, text.charCodeAt(i));
                }
            };

            writeString(0, 'RIFF');
            view.setUint32(4, 36 + outputLength * 2, true);
            writeString(8, 'WAVE');
            writeString(12, 'fmt ');
            view.setUint32(16, 16, true);
            view.setUint16(20, 1, true);
            view.setUint16(22, 1, true);
            view.setUint32(24, outputRate, true);
            view.setUint32(28, outputRate * 2, true);
            view.setUint16(32, 2, true);
            view.setUint16(34, 16, true);
            writeString(36, 'data');
            view.setUint32(40, outputLength * 2, true);

            for (let i = 0; i < outputLength; i++) {
                const position = i * inputRate / outputRate;
                const left = Math.floor(position);
                const fraction = position - left;
                const a = input[left] || 0;
                const b = input[Math.min(left + 1, input.length - 1)] || 0;
                const sample = Math.max(-1, Math.min(1, a + (b - a) * fraction));
                view.setInt16(
                    44 + i * 2,
                    sample < 0 ? sample * 32768 : sample * 32767,
                    true
                );
            }

            const output = new Uint8Array(wav);
            let binaryOutput = '';

            for (let i = 0; i < output.length; i += 32768) {
                binaryOutput += String.fromCharCode(
                    ...output.subarray(i, Math.min(i + 32768, output.length))
                );
            }

            return {
                sampleRate: outputRate,
                duration: audio.duration,
                channels: 1,
                wavBase64: btoa(binaryOutput)
            };
        }
    """, encoded)

    browser.close()

print("Writing WAV...")
destination.parent.mkdir(parents=True, exist_ok=True)
destination.write_bytes(base64.b64decode(result["wavBase64"]))

print("\nAudio extraction successful.")
print("Duration:", round(result["duration"], 2), "seconds")
print("Sample rate:", result["sampleRate"], "Hz")
print("Channels:", result["channels"])
print("WAV size:", round(destination.stat().st_size / (1024 * 1024), 2), "MB")
print("Saved:", destination.resolve())
