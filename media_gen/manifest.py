"""The manifest is the contract with the publisher.

It records what was rendered, at what size, and the SHA-256 of each file, so
the publish gate can attach an identity to a media file instead of trusting
its name.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class Asset:
    id: str
    kind: str  # "image" | "video"
    path: str
    platform: str
    width: int
    height: int
    sha256: str
    duration: float | None = None


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 256), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(
    assets: list[Asset],
    *,
    account: str,
    extra: dict | None = None,
) -> dict:
    document = {
        "generator": "social-media-generator",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "account": account,
        "assets": [
            {
                "id": asset.id,
                "kind": asset.kind,
                "path": asset.path,
                "platform": asset.platform,
                "width": asset.width,
                "height": asset.height,
                "duration": asset.duration,
                "sha256": asset.sha256,
            }
            for asset in assets
        ],
    }
    if extra:
        document["extra"] = extra
    return document


def write_manifest(path: str | Path, document: dict) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return target
