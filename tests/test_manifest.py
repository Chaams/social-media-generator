import hashlib
import json

from media_gen.manifest import Asset, build_manifest, sha256_file, write_manifest


def test_sha256_matches_hashlib(tmp_path):
    target = tmp_path / "f.bin"
    target.write_bytes(b"qistas" * 1000)
    assert sha256_file(target) == hashlib.sha256(b"qistas" * 1000).hexdigest()


def test_manifest_records_everything_the_gate_needs(tmp_path):
    document = build_manifest(
        [
            Asset(
                id="card",
                kind="image",
                path="card.jpg",
                platform="instagram_feed",
                width=1080,
                height=1350,
                sha256="a" * 64,
            ),
            Asset(
                id="reel",
                kind="video",
                path="reel.mp4",
                platform="instagram_reel",
                width=1080,
                height=1920,
                sha256="b" * 64,
                duration=7.5,
            ),
        ],
        account="acct",
    )
    assert document["account"] == "acct"
    assert document["generated_at"].endswith("+00:00")
    assert [asset["kind"] for asset in document["assets"]] == ["image", "video"]
    assert document["assets"][1]["duration"] == 7.5


def test_manifest_is_valid_json_on_disk(tmp_path):
    path = write_manifest(
        tmp_path / "manifest.json",
        build_manifest(
            [
                Asset(
                    id="x",
                    kind="image",
                    path="x.jpg",
                    platform="instagram_feed",
                    width=1080,
                    height=1350,
                    sha256="c" * 64,
                )
            ],
            account="acct",
        ),
    )
    loaded = json.loads(path.read_text(encoding="utf-8"))
    assert loaded["assets"][0]["id"] == "x"
