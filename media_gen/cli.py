"""Command line: one card, one reel, or a whole content file at once."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from . import __version__
from .cards import DEFAULT_PALETTE, Card, Palette, render_card
from .fonts import FontError, warn_if_unshapable
from .manifest import Asset, build_manifest, sha256_file, write_manifest
from .profiles import ProfileError, size
from .video import VideoError, build_reel


class ConfigError(RuntimeError):
    pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="media-gen",
        description="Render cards and vertical videos at platform sizes.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    card = sub.add_parser("card", help="render one card")
    card.add_argument("--headline", required=True)
    card.add_argument("--body", default="")
    card.add_argument("--footer", default="")
    card.add_argument("--index", default="")
    card.add_argument("--profile", default="instagram_feed")
    card.add_argument("--background")
    card.add_argument("--font-dir")
    card.add_argument("-o", "--out", type=Path, required=True)

    reel = sub.add_parser("reel", help="turn images into a vertical video")
    reel.add_argument("images", nargs="+", type=Path)
    reel.add_argument("-o", "--out", type=Path, required=True)
    reel.add_argument("--profile", default="instagram_reel")
    reel.add_argument("--seconds", type=float, default=2.5)
    reel.add_argument("--fps", type=int, default=30)
    reel.add_argument("--audio", type=Path)

    build = sub.add_parser("build", help="content file to cards, reel, manifest and posts")
    build.add_argument("content", type=Path)
    build.add_argument("--out", type=Path, default=Path("out"))
    build.add_argument("--profile", default="instagram_feed")
    build.add_argument("--reel-profile", default="instagram_reel")
    build.add_argument("--seconds", type=float, default=2.5)
    build.add_argument("--fps", type=int, default=30)
    build.add_argument("--no-reel", action="store_true")
    build.add_argument("--font-dir")
    build.add_argument("--account", default="demo")
    build.add_argument(
        "--media-base-url",
        help="prefix used to fill media_url in posts.yaml (the platform downloads from there)",
    )

    args = parser.parse_args(argv)
    try:
        if args.command == "card":
            return _card(args)
        if args.command == "reel":
            return _reel(args)
        return _build(args)
    except (ConfigError, FontError, ProfileError, VideoError, OSError, yaml.YAMLError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def _card(args) -> int:
    width, height = size(args.profile)
    path = render_card(
        Card(
            headline=args.headline,
            body=args.body,
            footer=args.footer,
            index=args.index,
            width=width,
            height=height,
            background=args.background,
            font_dir=args.font_dir,
        ),
        args.out,
    )
    print(f"{path}  {width}x{height}")
    return 0


def _reel(args) -> int:
    width, height = size(args.profile)
    path = build_reel(
        args.images,
        args.out,
        fps=args.fps,
        seconds=args.seconds,
        width=width,
        height=height,
        audio=args.audio,
    )
    print(f"{path}  {width}x{height}  {len(args.images) * args.seconds:.1f}s")
    return 0


def _build(args) -> int:
    data = yaml.safe_load(args.content.read_text("utf-8")) or {}
    items = data.get("items") or []
    if not items:
        raise ConfigError(f"no `items` in {args.content}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    reel_dir = out / "reel"
    if not args.no_reel:
        reel_dir.mkdir(parents=True, exist_ok=True)

    palette = _palette(data.get("palette"))
    footer = str(data.get("footer") or data.get("brand") or "")
    hashtags = str(data.get("hashtags") or "").strip()
    width, height = size(args.profile)
    reel_width, reel_height = size(args.reel_profile)

    assets: list[Asset] = []
    posts: list[dict] = []
    reel_cards: list[Path] = []
    warnings: set[str] = set()

    for position, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ConfigError(f"item {position} is not a mapping")
        headline = str(item.get("headline") or "").strip()
        body = str(item.get("body") or "").strip()
        if not headline:
            raise ConfigError(f"item {position} has no headline")
        slug = str(item.get("id") or f"{position:02d}")
        index = f"{position:02d}"

        warning = warn_if_unshapable(f"{headline} {body}")
        if warning:
            warnings.add(warning)

        still = render_card(
            Card(
                headline=headline,
                body=body,
                footer=footer,
                index=index,
                width=width,
                height=height,
                palette=palette,
                background=item.get("background"),
                font_dir=args.font_dir,
            ),
            out / f"{slug}.jpg",
        )
        assets.append(
            Asset(
                id=slug,
                kind="image",
                path=still.name,
                platform=args.profile,
                width=width,
                height=height,
                sha256=sha256_file(still),
            )
        )
        posts.append(
            {
                "id": slug,
                "platform": args.profile,
                "media": still.name,
                "caption": _caption(headline, body, hashtags),
                **_media_url(args.media_base_url, still.name),
            }
        )

        if not args.no_reel:
            card = render_card(
                Card(
                    headline=headline,
                    body=body,
                    footer=footer,
                    index=index,
                    width=reel_width,
                    height=reel_height,
                    palette=palette,
                    background=item.get("background"),
                    font_dir=args.font_dir,
                ),
                reel_dir / f"{slug}.jpg",
            )
            reel_cards.append(card)
            assets.append(
                Asset(
                    id=f"{slug}-reel-card",
                    kind="image",
                    path=f"reel/{card.name}",
                    platform=args.reel_profile,
                    width=reel_width,
                    height=reel_height,
                    sha256=sha256_file(card),
                )
            )

    if not args.no_reel:
        video = build_reel(
            reel_cards,
            out / "reel.mp4",
            fps=args.fps,
            seconds=args.seconds,
            width=reel_width,
            height=reel_height,
        )
        assets.append(
            Asset(
                id="reel",
                kind="video",
                path=video.name,
                platform=args.reel_profile,
                width=reel_width,
                height=reel_height,
                sha256=sha256_file(video),
                duration=round(len(reel_cards) * args.seconds, 3),
            )
        )
        posts.append(
            {
                "id": "reel",
                "platform": args.reel_profile,
                "media": video.name,
                "caption": _caption(str(data.get("brand") or ""), "", hashtags),
                **_media_url(args.media_base_url, video.name),
            }
        )

    write_manifest(
        out / "manifest.json",
        build_manifest(assets, account=args.account, extra={"content": str(args.content.name)}),
    )
    _write_posts(out / "posts.yaml", args.account, posts)

    for warning in sorted(warnings):
        print(warning, file=sys.stderr)

    print(_table(assets))
    print(f"\n{out / 'manifest.json'}\n{out / 'posts.yaml'}")
    return 0


def _caption(headline: str, body: str, hashtags: str) -> str:
    parts = [part for part in (headline.strip(), body.strip(), hashtags.strip()) if part]
    return "\n\n".join(parts)


def _media_url(base: str | None, name: str) -> dict:
    if not base:
        return {}
    return {"media_url": f"{base.rstrip('/')}/{name}"}


def _write_posts(path: Path, account: str, posts: list[dict]) -> None:
    document = {
        "account": {
            "label": account,
            "instagram_id": "17841400000000000",
            "facebook_page_id": "10290000000000000",
        },
        "posts": posts,
    }
    header = (
        "# Generated by social-media-generator.\n"
        "# The ids are placeholders: replace them with the real Instagram user id and\n"
        "# Facebook Page id, and add media_url (or use --media-base-url) before --live.\n"
    )
    path.write_text(
        header + yaml.dump(document, Dumper=_Dumper, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


class _Dumper(yaml.SafeDumper):
    """Captions are multi-line text: keep them readable and byte-exact."""


def _represent_text(dumper: yaml.SafeDumper, value: str):
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_Dumper.add_representer(str, _represent_text)


def _table(assets: list[Asset]) -> str:
    lines = ["| File | Kind | Size | SHA-256 |", "| --- | --- | --- | --- |"]
    for asset in assets:
        duration = f" {asset.duration:.1f}s" if asset.duration else ""
        lines.append(
            f"| `{asset.path}` | {asset.kind} | {asset.width}x{asset.height}{duration} | "
            f"`{asset.sha256[:12]}` |"
        )
    return "\n".join(lines)


def _palette(raw: dict | None) -> Palette:
    if not raw:
        return DEFAULT_PALETTE
    values: dict = {}
    for key in ("top", "bottom", "ink", "muted", "accent"):
        if key not in raw:
            continue
        value = raw[key]
        if isinstance(value, str):
            values[key] = _hex(value)
        else:
            values[key] = tuple(int(channel) for channel in value)
    return Palette(**values)


def _hex(value: str) -> tuple[int, int, int]:
    text = value.lstrip("#")
    if len(text) != 6:
        raise ConfigError(f"colour {value!r} is not #rrggbb")
    return tuple(int(text[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
