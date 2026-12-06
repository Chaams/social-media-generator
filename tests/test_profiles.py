import pytest

from media_gen.profiles import ProfileError, size


def test_sizes_match_the_publishing_windows():
    width, height = size("instagram_feed")
    assert 0.8 <= width / height <= 1.91

    width, height = size("instagram_reel")
    assert 0.50 <= width / height <= 0.62


def test_unknown_profile_lists_the_known_ones():
    with pytest.raises(ProfileError, match="instagram_feed"):
        size("tiktok")
