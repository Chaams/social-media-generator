import json
import shutil
import subprocess

import pytest

from media_gen.cards import Card, render_card
from media_gen.video import VideoError, build_reel

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is required")


def probe(path):
    proc = subprocess.run(
        [
            "ffprobe", "-v", "error", "-print_format", "json",
            "-show_format", "-show_streams", str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def test_reel_has_the_platform_size_and_duration(tmp_path):
    images = [
        render_card(Card(headline=f"Card {index}", width=1080, height=1920),
                    tmp_path / f"{index}.jpg")
        for index in range(2)
    ]

    out = build_reel(images, tmp_path / "reel.mp4", fps=15, seconds=1.0, width=1080, height=1920)

    data = probe(out)
    video = next(stream for stream in data["streams"] if stream["codec_type"] == "video")
    assert (video["width"], video["height"]) == (1080, 1920)
    assert video["codec_name"] == "h264"
    assert float(data["format"]["duration"]) == pytest.approx(2.0, abs=0.35)


def test_no_images_is_an_error(tmp_path):
    with pytest.raises(VideoError):
        build_reel([], tmp_path / "reel.mp4")
