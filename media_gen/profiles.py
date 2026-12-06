"""Output sizes, kept next to the code that renders them.

These are the sizes the publishing APIs expect, not the sizes a designer likes.
The gate in social-publish-gate validates the ratio again: if the two files ever
disagree, the gate is the one that refuses.
"""

from __future__ import annotations

PROFILES: dict[str, tuple[int, int]] = {
    "instagram_feed": (1080, 1350),     # 4:5
    "instagram_square": (1080, 1080),   # 1:1
    "instagram_story": (1080, 1920),    # 9:16
    "instagram_reel": (1080, 1920),     # 9:16
    "facebook_photo": (1200, 630),      # 1.91:1
    "linkedin_post": (1200, 627),
}


class ProfileError(KeyError):
    pass


def size(profile: str) -> tuple[int, int]:
    try:
        return PROFILES[profile]
    except KeyError as exc:
        known = ", ".join(sorted(PROFILES))
        raise ProfileError(f"unknown profile {profile!r}; known profiles: {known}") from exc
