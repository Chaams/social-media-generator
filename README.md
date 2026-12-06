# social-media-generator

> Text in, platform-ready media out: a 4:5 card and a 9:16 reel, a manifest with SHA-256, and a `posts.yaml` that [social-publish-gate](https://github.com/Chaams/social-publish-gate) accepts without editing.

The publishing part is deliberately elsewhere. This repository only produces files whose size, ratio and encoding are already what the platform expects, so the gate has something correct to validate.

## One command

```bash
media-gen build examples/content.yaml --out out
```

```
| File | Kind | Size | SHA-256 |
| --- | --- | --- | --- |
| `dialect.jpg` | image | 1080x1350 | `2faa6e8a5c93` |
| `reel/dialect.jpg` | image | 1080x1920 | `1ca1c4e5e7ae` |
| `quota.jpg` | image | 1080x1350 | `ef146de1e991` |
| `reel/quota.jpg` | image | 1080x1920 | `bdfc91cc4d72` |
| `proof.jpg` | image | 1080x1350 | `037931d2d60b` |
| `reel/proof.jpg` | image | 1080x1920 | `935c68565cb5` |
| `reel.mp4` | video | 1080x1920 6.0s | `d81d79bbc7b1` |
```

Plus `manifest.json` and `posts.yaml`. The run above took a few seconds on a laptop; the reel is H.264 at 30 fps.

A card, on its own:

```bash
media-gen card --headline "A gate that says no" --body "Five metrics, one exit code." \
               --footer "qistas" --index 01 -o out/card.jpg
```

## Content file

```yaml
brand: Qistas
footer: chaams.github.io/qistas
hashtags: "#qa #llm #arabic"

palette:          # optional, all values are #rrggbb
  top: "#1a1c22"
  accent: "#e87a28"

items:
  - id: dialect
    headline: A gate that says no
    body: >-
      Qistas blocks the pull request when an Arabic answer drifts to the wrong
      dialect.
    background: photos/office.jpg   # optional; gradient otherwise
```

Every item becomes a still at `--profile` and a second still at `--reel-profile`, then the reel cards are joined into one video. The caption in `posts.yaml` is headline, body and hashtags, separated by blank lines.

## Why there are two sets of cards

A 4:5 card cropped to 9:16 loses the sides, and the safe margins are the first thing to go. Rendering a second card at 1080x1920 costs a fraction of a second and keeps the text inside the frame. The reel is therefore not a crop of the feed image, it is a re-layout.

## Paired with the gate

```bash
media-gen build content.yaml --out out --media-base-url https://cdn.example.com/posts
publish-gate check out/posts.yaml        # local rules, no network
publish-gate publish out/posts.yaml      # dry run, then --live with a token
```

`media-gen` writes the account ids as placeholders and says so in a comment at the top of `posts.yaml`. Replace them before `--live`; the gate refuses the run when an id is missing.

## Design decisions

- **Deterministic.** The same content produces the same bytes, so a visual diff between two versions means something.
- **Sizes are data.** `media_gen/profiles.py` holds the platform sizes, next to the code that uses them, and the gate re-validates the ratio afterwards. If the two ever disagree, the gate refuses.
- **No generative model.** Text, palette, optional photo. A model that redraws the layout every run cannot be diffed, and this pipeline is built to be diffed.
- **Two passes for the video.** One clip per card, then a concat: when ffmpeg fails, the error names the file.

## Known limits

- **Arabic is not shaped on this machine.** Pillow needs `libraqm` to join Arabic letters and run right-to-left. The current build reports `raqm False`, so the tool prints a warning when it detects Arabic instead of drawing disconnected letters. Install a Pillow build with raqm, or pre-render Arabic text in an image. The same applies to other complex scripts.
- **Font discovery is a guess.** Segoe UI on Windows, DejaVu or Liberation on Linux, Arial on macOS. `--font-dir` overrides it. A font without the needed glyphs draws boxes, and the tool cannot tell.
- **No audio, no subtitles, no voiceover.** `media-gen reel --audio` muxes an existing track; nothing is generated.
- **The only motion is a slow zoom.** No transitions between cards beyond a short fade to black.
- **JPEG for stills.** Instagram's publishing API only takes JPEG for feed images; the gate enforces it, so PNG cards must be converted before publishing.
- **Hosting is out of scope.** The platform downloads `media_url`; this tool writes files and a URL prefix, it does not upload anywhere.
- **Long single words are hard-split.** A 60-character token will break mid-word rather than overflow.

## Tests

21 tests. The card and manifest tests run without ffmpeg; the video and end-to-end tests skip when ffmpeg is absent.

```bash
pip install -e ".[dev]"
pytest
```

MIT.
