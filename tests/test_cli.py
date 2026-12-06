import json
import shutil

import pytest
import yaml

from media_gen.cli import main

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is required")

CONTENT = """
brand: Qistas
footer: chaams.github.io/qistas
hashtags: "#qa #llm"
items:
  - id: one
    headline: A gate that says no
    body: It blocks the merge when quality drops.
  - id: two
    headline: Twenty-five, not twenty-six
    body: The quota is read before the call.
"""


def content_file(tmp_path):
    path = tmp_path / "content.yaml"
    path.write_text(CONTENT, encoding="utf-8")
    return path


@needs_ffmpeg
def test_build_writes_stills_reel_manifest_and_posts(tmp_path, capsys):
    out = tmp_path / "out"
    assert main(["build", str(content_file(tmp_path)), "--out", str(out), "--seconds", "1", "--fps", "15"]) == 0

    for name in ("one.jpg", "two.jpg", "reel.mp4", "manifest.json", "posts.yaml"):
        assert (out / name).is_file(), name
    assert (out / "reel" / "one.jpg").is_file()

    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["assets"]) == 5  # 2 stills + 2 reel cards + 1 video

    posts = yaml.safe_load((out / "posts.yaml").read_text(encoding="utf-8"))
    assert [post["id"] for post in posts["posts"]] == ["one", "two", "reel"]
    assert posts["posts"][0]["platform"] == "instagram_feed"
    assert "#qa" in posts["posts"][0]["caption"]


@needs_ffmpeg
def test_media_base_url_fills_the_url_the_platform_downloads(tmp_path):
    out = tmp_path / "out"
    main(
        [
            "build", str(content_file(tmp_path)), "--out", str(out),
            "--seconds", "1", "--fps", "15",
            "--media-base-url", "https://cdn.example.com/posts/",
        ]
    )
    posts = yaml.safe_load((out / "posts.yaml").read_text(encoding="utf-8"))
    assert posts["posts"][0]["media_url"] == "https://cdn.example.com/posts/one.jpg"


@needs_ffmpeg
def test_captions_survive_the_yaml_round_trip(tmp_path):
    """The caption is written for a reader and parsed by the gate: same string."""
    out = tmp_path / "out"
    main(["build", str(content_file(tmp_path)), "--out", str(out), "--no-reel"])
    posts = yaml.safe_load((out / "posts.yaml").read_text(encoding="utf-8"))
    caption = posts["posts"][0]["caption"]
    assert caption == (
        "A gate that says no\n\n"
        "It blocks the merge when quality drops.\n\n"
        "#qa #llm"
    )
    assert "|" in (out / "posts.yaml").read_text(encoding="utf-8")


@needs_ffmpeg
def test_no_reel_skips_the_video(tmp_path):
    out = tmp_path / "out"
    assert main(["build", str(content_file(tmp_path)), "--out", str(out), "--no-reel"]) == 0
    assert not (out / "reel.mp4").exists()
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["assets"]) == 2


def test_card_command_writes_one_file(tmp_path, capsys):
    target = tmp_path / "one.jpg"
    assert main(["card", "--headline", "Hello", "-o", str(target)]) == 0
    assert target.is_file()
    assert "1080x1350" in capsys.readouterr().out


def test_a_content_file_without_items_is_refused(tmp_path, capsys):
    path = tmp_path / "empty.yaml"
    path.write_text("brand: nothing\n", encoding="utf-8")
    assert main(["build", str(path), "--out", str(tmp_path / "out")]) == 2
    assert "items" in capsys.readouterr().err


def test_an_item_without_a_headline_is_refused(tmp_path, capsys):
    path = tmp_path / "bad.yaml"
    path.write_text("items:\n  - body: no headline\n", encoding="utf-8")
    assert main(["build", str(path), "--out", str(tmp_path / "out")]) == 2
    assert "headline" in capsys.readouterr().err
