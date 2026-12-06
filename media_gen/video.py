"""Turn still cards into a vertical video with ffmpeg.

One clip per card, then a concat. Two passes instead of a single huge filter
graph, because a failing filter graph is much harder to read than a failing
clip: when something breaks, the error names the file.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path


class VideoError(RuntimeError):
    pass


def build_reel(
    images: list[str | Path],
    out: str | Path,
    *,
    fps: int = 30,
    seconds: float = 2.5,
    width: int = 1080,
    height: int = 1920,
    zoom: float = 0.08,
    audio: str | Path | None = None,
) -> Path:
    if not images:
        raise VideoError("no images to build a reel from")

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise VideoError("ffmpeg not found on PATH")

    target = Path(out)
    target.parent.mkdir(parents=True, exist_ok=True)
    frames = max(1, round(seconds * fps))

    with tempfile.TemporaryDirectory(prefix="reel-") as folder:
        clips: list[Path] = []
        for index, image in enumerate(images):
            clip = Path(folder) / f"clip_{index:03d}.mp4"
            _render_clip(
                ffmpeg, Path(image), clip, fps, seconds, width, height, zoom, frames
            )
            clips.append(clip)

        listing = Path(folder) / "list.txt"
        listing.write_text(
            "\n".join(f"file '{clip.as_posix()}'" for clip in clips) + "\n",
            encoding="utf-8",
        )

        args = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(listing),
        ]
        if audio:
            args += ["-i", str(audio), "-c:a", "aac", "-b:a", "128k", "-shortest"]
        args += ["-c:v", "copy", "-movflags", "+faststart", str(target)]
        _run(args)

    return target


def _render_clip(
    ffmpeg: str,
    image: Path,
    clip: Path,
    fps: int,
    seconds: float,
    width: int,
    height: int,
    zoom: float,
    frames: int,
) -> None:
    fade = 0.25
    filter_graph = (
        f"scale={width * 2}:{height * 2}:force_original_aspect_ratio=increase,"
        f"crop={width * 2}:{height * 2},"
        f"zoompan=z='min(1+{zoom}*on/{frames},{1 + zoom})':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s={width}x{height}:fps={fps},"
        f"fade=t=in:st=0:d={fade},"
        f"fade=t=out:st={max(0.0, seconds - fade):.2f}:d={fade},"
        f"format=yuv420p"
    )
    _run(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(image),
            "-vf",
            filter_graph,
            "-t",
            f"{seconds:.3f}",
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-an",
            str(clip),
        ]
    )


def _run(args: list[str]) -> None:
    proc = subprocess.run(args, capture_output=True, text=True, timeout=600)
    if proc.returncode != 0:
        tail = (proc.stderr or "").strip().splitlines()[-6:]
        raise VideoError("ffmpeg failed:\n" + "\n".join(tail))
