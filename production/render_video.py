
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"

AUDIO = OUTPUT_DIR / "voiceover.mp3"
SUBTITLES = OUTPUT_DIR / "subtitles.srt"
BACKGROUND = OUTPUT_DIR / "background.png"
VIDEO = OUTPUT_DIR / "final_reel.mp4"

WIDTH = 1080
HEIGHT = 1920
FPS = 30


def create_background():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    image = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = image.load()

    # Dark cinematic gradient.
    for y in range(HEIGHT):
        for x in range(WIDTH):
            glow = max(0, 1 - (((x - 800) ** 2 +
                                (y - 500) ** 2) ** 0.5) / 1100)

            r = int(8 + glow * 18)
            g = int(12 + glow * 20)
            b = int(25 + glow * 55)

            pixels[x, y] = (r, g, b)

    draw = ImageDraw.Draw(image, "RGBA")

    # Abstract glowing geometric elements.
    draw.ellipse(
        (650, 250, 1250, 850),
        outline=(65, 140, 255, 55),
        width=8
    )

    draw.ellipse(
        (-250, 1100, 450, 1800),
        outline=(100, 80, 255, 45),
        width=8
    )

    draw.rounded_rectangle(
        (75, 180, 1005, 1740),
        radius=45,
        outline=(120, 160, 255, 35),
        width=3
    )

    # Add a subtle blurred glow.
    image = image.filter(
        ImageFilter.GaussianBlur(radius=2)
    )

    image.save(BACKGROUND)

    print("Background created.")


def render_video():
    if not AUDIO.exists():
        raise FileNotFoundError("Voiceover MP3 is missing.")

    if not SUBTITLES.exists():
        raise FileNotFoundError("Subtitle file is missing.")

    create_background()

    # Obtain exact audio duration.
    probe = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(AUDIO)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    duration = float(probe.stdout.strip())

    # Render cinematic vertical video.
    subtitle_filter = (
        "subtitles=output/subtitles.srt:"
        "force_style='FontName=DejaVu Sans,"
        "FontSize=22,"
        "Bold=1,"
        "PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,"
        "Outline=3,"
        "Shadow=1,"
        "Alignment=2,"
        "MarginV=300'"
    )

    command = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-framerate", str(FPS),
        "-i", str(BACKGROUND),
        "-i", str(AUDIO),
        "-t", str(duration),
        "-vf",
        (
            "zoompan="
            "z='min(zoom+0.00015,1.08)':"
            "x='iw/2-(iw/zoom/2)':"
            "y='ih/2-(ih/zoom/2)':"
            f"d=1:s={WIDTH}x{HEIGHT}:fps={FPS},"
            + subtitle_filter
        ),
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(VIDEO)
    ]

    print("Rendering vertical Reel...")

    subprocess.run(command, check=True)

    print("Video successfully created:", VIDEO)


if __name__ == "__main__":
    render_video()
