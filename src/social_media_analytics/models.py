"""Core data model for social media posts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Post:
    """A single social media post with engagement counters.

    Attributes:
        platform: Platform name, e.g. "wechat", "xiaohongshu", "bilibili".
        published_at: Publication datetime (naive local time is accepted).
        reads: Read / view / impression count. Must be >= 0.
        likes: Like count. Must be >= 0.
        comments: Comment count. Must be >= 0.
        shares: Share / repost count. Must be >= 0.
        followers_gained: New followers attributed to this post. May be
            negative if the platform reports net loss; kept as-is.
        title: Optional post title or identifier for display in rankings.
    """

    platform: str
    published_at: datetime
    reads: int
    likes: int
    comments: int
    shares: int
    followers_gained: int
    title: str = ""

    def __post_init__(self) -> None:
        if not self.platform or not self.platform.strip():
            raise ValueError("platform must be a non-empty string")
        for name in ("reads", "likes", "comments", "shares"):
            value = getattr(self, name)
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"{name} must be an int, got {type(value).__name__}")
            if value < 0:
                raise ValueError(f"{name} must be >= 0, got {value}")
        if not isinstance(self.followers_gained, int) or isinstance(
            self.followers_gained, bool
        ):
            raise ValueError("followers_gained must be an int")
        if not isinstance(self.published_at, datetime):
            raise ValueError("published_at must be a datetime")

    @property
    def interactions(self) -> int:
        """Total interactions: likes + comments + shares."""
        return self.likes + self.comments + self.shares
