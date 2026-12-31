
import asyncio
import json
from pathlib import Path

import edge_tts


BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "output" / "idea.json"
OUTPUT_DIR = BASE_DIR / "output"

VOICE = "en-US-GuyNeural"
RATE = "+0%"
VOLUME = "+0%"


def format_timestamp(seconds):
    milliseconds = round(seconds * 1000)

    hours = milliseconds // 3600000
    milliseconds %= 3600000

    minutes = milliseconds // 60000
    milliseconds %= 60000

    secs = milliseconds // 1000
    milliseconds %= 1000

    return (
        f"{hours:02}:"
        f"{minutes:02}:"
        f"{secs:02},"
        f"{milliseconds:03}"
    )


async def generate_voice():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Missing input file: {INPUT_FILE}"
        )

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    idea = data.get("idea", data)

    script = str(idea.get("script", "")).strip()

    if not script:
        raise ValueError("The Reel script is empty.")

    audio_file = OUTPUT_DIR / "voiceover.mp3"
    subtitle_file = OUTPUT_DIR / "subtitles.srt"

    print("Generating AI voiceover...")

    communicate = edge_tts.Communicate(
        script,
        VOICE,
        rate=RATE,
        volume=VOLUME
    )

    audio_chunks = []
    words = []

    async for event in communicate.stream():

        if event["type"] == "audio":
            audio_chunks.append(event["data"])

        elif event["type"] == "WordBoundary":
            words.append({
                "text": event["text"],
                "start": event["offset"] / 10_000_000,
                "end": (
                    event["offset"] + event["duration"]
                ) / 10_000_000
            })

    if not audio_chunks:
        raise RuntimeError("Voice generation returned no audio.")

    with open(audio_file, "wb") as file:
        for chunk in audio_chunks:
            file.write(chunk)

    print("Voiceover saved:", audio_file)

    if not words:
        raise RuntimeError(
            "No word timing data received from voice service."
        )

    # Group words into readable subtitle lines.
    groups = [
        words[i:i + 5]
        for i in range(0, len(words), 5)
    ]

    with open(
        subtitle_file,
        "w",
        encoding="utf-8"
    ) as file:

        for index, group in enumerate(groups, start=1):

            start = group[0]["start"]
            end = group[-1]["end"]

            caption = " ".join(
                word["text"] for word in group
            )

            file.write(
                f"{index}\n"
                f"{format_timestamp(start)} --> "
                f"{format_timestamp(end)}\n"
                f"{caption}\n\n"
            )

    print("Subtitles saved:", subtitle_file)
    print("Voice generation completed successfully.")


if __name__ == "__main__":
    asyncio.run(generate_voice())
