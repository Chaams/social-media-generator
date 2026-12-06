from PIL import Image

from media_gen.cards import Card, Palette, render_card


def test_jpeg_size_and_mode(tmp_path):
    out = render_card(
        Card(headline="A gate that says no", width=1080, height=1350),
        tmp_path / "card.jpg",
    )
    with Image.open(out) as image:
        assert image.size == (1080, 1350)
        assert image.mode == "RGB"
        assert image.format == "JPEG"


def test_png_is_written_as_png(tmp_path):
    out = render_card(
        Card(headline="Square", width=1080, height=1080), tmp_path / "card.png"
    )
    with Image.open(out) as image:
        assert image.format == "PNG"


def test_the_same_content_gives_the_same_bytes(tmp_path):
    card = Card(headline="Deterministic", body="Same input, same file.", footer="qistas")
    one = render_card(card, tmp_path / "one.jpg")
    two = render_card(card, tmp_path / "two.jpg")
    assert one.read_bytes() == two.read_bytes()


def test_a_very_long_headline_does_not_overflow(tmp_path):
    card = Card(
        headline="A headline " * 40,
        body="A body paragraph that is also far too long. " * 20,
        width=1080,
        height=1350,
    )
    out = render_card(card, tmp_path / "long.jpg")
    with Image.open(out) as image:
        assert image.size == (1080, 1350)


def test_a_palette_changes_the_output(tmp_path):
    plain = render_card(Card(headline="Palette"), tmp_path / "plain.jpg")
    orange = render_card(
        Card(headline="Palette", palette=Palette(accent=(255, 0, 0))),
        tmp_path / "orange.jpg",
    )
    assert plain.read_bytes() != orange.read_bytes()


def test_a_background_image_replaces_the_gradient(tmp_path):
    photo = tmp_path / "photo.png"
    Image.new("RGB", (600, 600), (200, 30, 30)).save(photo)

    with_photo = render_card(
        Card(headline="Background", background=str(photo)), tmp_path / "with.jpg"
    )
    without = render_card(Card(headline="Background"), tmp_path / "without.jpg")
    assert with_photo.read_bytes() != without.read_bytes()


def test_text_is_wrapped_inside_the_card(tmp_path):
    card = Card(headline="Qistas blocks a merge when the Arabic answer drifts", width=1080, height=1350)
    out = render_card(card, tmp_path / "wrap.jpg")
    with Image.open(out) as image:
        # the top-left corner is background, not ink: text respects the margin
        assert image.getpixel((5, 5))[0] < 60
