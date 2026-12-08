"""Engagement-rate metrics and aggregation.

Engagement rate definition:
    engagement_rate = (likes + comments + shares) / reads

Zero-reads handling (explicit):
    - A single post with reads == 0 has engagement_rate == 0.0. The rate is
      mathematically undefined there; returning 0.0 keeps ranking and
      display total-ordered without inventing engagement. Use
      ``has_valid_rate(post)`` to tell "really 0%" apart from "no reads".
    - Weighted (overall) rate = total_interactions / total_reads, or 0.0
      when total_reads == 0.
    - Mean per-post rate averages only posts with reads > 0, or 0.0 when
      no such post exists.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .models import Post


def interactions(post: Post) -> int:
    """Likes + comments + shares for one post."""
    return post.likes + post.comments + post.shares


def has_valid_rate(post: Post) -> bool:
    """True when the post's engagement rate is mathematically defined."""
    return post.reads > 0


def engagement_rate(post: Post) -> float:
    """(likes + comments + shares) / reads; 0.0 when reads == 0."""
    if post.reads == 0:
        return 0.0
    return interactions(post) / post.reads


@dataclass(frozen=True)
class AggregateMetrics:
    """Aggregated metrics for a group of posts (platform, period, ...)."""

    key: str
    post_count: int
    total_reads: int
    total_likes: int
    total_comments: int
    total_shares: int
    total_interactions: int
    total_followers_gained: int
    engagement_rate: float  # weighted: total_interactions / total_reads
    avg_engagement_rate: float  # mean of per-post rates (reads > 0 only)
    avg_reads: float

    @property
    def avg_interactions(self) -> float:
        return self.total_interactions / self.post_count if self.post_count else 0.0


def aggregate(posts: Iterable[Post], key: str = "all") -> AggregateMetrics:
    """Aggregate a collection of posts into one metrics record."""
    post_list = list(posts)
    total_reads = sum(p.reads for p in post_list)
    total_interactions = sum(interactions(p) for p in post_list)
    valid_rates = [engagement_rate(p) for p in post_list if p.reads > 0]
    return AggregateMetrics(
        key=key,
        post_count=len(post_list),
        total_reads=total_reads,
        total_likes=sum(p.likes for p in post_list),
        total_comments=sum(p.comments for p in post_list),
        total_shares=sum(p.shares for p in post_list),
        total_interactions=total_interactions,
        total_followers_gained=sum(p.followers_gained for p in post_list),
        engagement_rate=(total_interactions / total_reads) if total_reads > 0 else 0.0,
        avg_engagement_rate=(sum(valid_rates) / len(valid_rates)) if valid_rates else 0.0,
        avg_reads=(total_reads / len(post_list)) if post_list else 0.0,
    )


def aggregate_by_platform(posts: Iterable[Post]) -> dict[str, AggregateMetrics]:
    """Group posts by platform; result keys sorted by platform name."""
    groups: dict[str, list[Post]] = {}
    for post in posts:
        groups.setdefault(post.platform, []).append(post)
    return {name: aggregate(groups[name], key=name) for name in sorted(groups)}


def period_key(post: Post, period: str) -> str:
    """Bucket label for a post: day YYYY-MM-DD, week YYYY-Www, month YYYY-MM."""
    moment = post.published_at
    if period == "day":
        return moment.strftime("%Y-%m-%d")
    if period == "month":
        return moment.strftime("%Y-%m")
    if period == "week":
        iso = moment.isocalendar()
        return f"{iso[0]:04d}-W{iso[1]:02d}"
    raise ValueError(f"unknown period: {period!r} (expected day, week or month)")


def aggregate_by_period(
    posts: Iterable[Post], period: str = "week"
) -> dict[str, AggregateMetrics]:
    """Group posts by day / ISO week / month; keys in chronological order."""
    groups: dict[str, list[Post]] = {}
    for post in posts:
        groups.setdefault(period_key(post, period), []).append(post)
    return {name: aggregate(groups[name], key=name) for name in sorted(groups)}
