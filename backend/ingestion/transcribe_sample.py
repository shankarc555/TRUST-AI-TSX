from faster_whisper import WhisperModel
from pathlib import Path

audio = "knowledge_base/processed/01_probated_canadian_estate.wav"
output = Path("knowledge_base/processed/01_probated_canadian_estate_transcript.txt")

print("Loading Faster-Whisper base.en on CPU...")
model = WhisperModel("base.en", device="cpu", compute_type="int8")

print("Transcribing audio...")
segments, info = model.transcribe(audio, beam_size=5, vad_filter=True)

lines = []
for segment in segments:
    line = f"[{segment.start:.2f}-{segment.end:.2f}] {segment.text.strip()}"
    print(line)
    lines.append(line)

output.write_text("\n".join(lines), encoding="utf-8")
print(f"\nTranscript saved: {output}")
