
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline
from faster_whisper import WhisperModel

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "output"

VOICE = "af_bella"
SPEED = 0.96
SAMPLE_RATE = 24000


def main():
    OUT.mkdir(exist_ok=True)

    with open(OUT / "idea.json", encoding="utf-8") as f:
        idea = json.load(f)["idea"]

    script = idea["script"].strip()

    sentences = re.split(r'(?<=[.!?])\s+', script)
    sentences = [s.strip() for s in sentences if s.strip()]

    print("Loading Kokoro voice model...")
    pipeline = KPipeline(lang_code="a", device="cpu")

    audio_parts = []

    for i, sentence in enumerate(sentences):
        print(f"Generating sentence {i + 1}/{len(sentences)}")

        for result in pipeline(
            sentence,
            voice=VOICE,
            speed=SPEED
        ):
            audio = result[2]
            if audio is not None:
                audio_parts.append(np.asarray(audio, dtype=np.float32))

        # Natural pauses between sentences
        audio_parts.append(np.zeros(int(SAMPLE_RATE * 0.28), dtype=np.float32))

    if not audio_parts:
        raise RuntimeError("Kokoro generated no audio.")

    combined = np.concatenate(audio_parts)

    wav_path = OUT / "voiceover.wav"
    sf.write(wav_path, combined, SAMPLE_RATE)

    subprocess.run([
        "ffmpeg", "-y",
        "-i", str(wav_path),
        "-codec:a", "libmp3lame",
        "-q:a", "2",
        str(OUT / "voiceover.mp3")
    ], check=True)

    print("Transcribing voice for accurate captions...")

    model = WhisperModel("tiny.en", device="cpu", compute_type="int8")

    segments, _ = model.transcribe(
        str(wav_path),
        word_timestamps=True,
        vad_filter=False
    )

    subtitles = []
    counter = 1

    def timestamp(seconds):
        ms = int(seconds * 1000)
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    for segment in segments:
        words = segment.words or []

        for start in range(0, len(words), 5):
            group = words[start:start + 5]
            if not group:
                continue

            text = " ".join(w.word.strip() for w in group).strip()

            subtitles.append(
                f"{counter}\n"
                f"{timestamp(group[0].start)} --> "
                f"{timestamp(group[-1].end)}\n"
                f"{text}\n"
            )
            counter += 1

    with open(OUT / "subtitles.srt", "w", encoding="utf-8") as f:
        f.write("\n".join(subtitles))

    print("Voice and subtitles generated successfully.")


if __name__ == "__main__":
    main()
