"""Content performance ranking and platform comparison."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .metrics import AggregateMetrics, aggregate_by_platform, engagement_rate, interactions
from .models import Post

RANKING_DIMENSIONS = ("engagement_rate", "reads", "followers_gained", "interactions", "likes")


def _dimension_value(post: Post, by: str) -> float:
    if by == "engagement_rate":
        return engagement_rate(post)
    if by == "reads":
        return float(post.reads)
    if by == "followers_gained":
        return float(post.followers_gained)
    if by == "interactions":
        return float(interactions(post))
    if by == "likes":
        return float(post.likes)
    raise ValueError(
        f"unknown ranking dimension: {by!r} (expected one of {', '.join(RANKING_DIMENSIONS)})"
    )


def rank_posts(
    posts: Iterable[Post], by: str = "engagement_rate", *, descending: bool = True
) -> list[Post]:
    """Sort posts by one dimension.

    Tie-breaking is deterministic: higher reads first, then newer posts
    first, then title A-Z, then platform A-Z. The tie-break order is the
    same for ascending and descending sorts so Top and Bottom lists are
    mirror-consistent.
    """
    post_list = list(posts)
    # Validate dimension even for empty input.
    if by not in RANKING_DIMENSIONS:
        raise ValueError(
            f"unknown ranking dimension: {by!r} (expected one of {', '.join(RANKING_DIMENSIONS)})"
        )

    def sort_key(post: Post):
        return (
            _dimension_value(post, by),
            post.reads,
            post.published_at.timestamp(),
        )

    # Stable two-pass sort: first by tie-breakers (title/platform asc),
    # then by the main key so equal main keys keep tie-break order.
    post_list.sort(key=lambda p: (p.title, p.platform))
    post_list.sort(key=sort_key, reverse=descending)
    return post_list


def top_posts(posts: Iterable[Post], n: int = 5, by: str = "engagement_rate") -> list[Post]:
    """The n best posts by the given dimension (fewer if data is smaller)."""
    if n < 0:
        raise ValueError("n must be >= 0")
    return rank_posts(posts, by=by, descending=True)[:n]


def bottom_posts(posts: Iterable[Post], n: int = 5, by: str = "engagement_rate") -> list[Post]:
    """The n weakest posts by the given dimension, weakest first."""
    if n < 0:
        raise ValueError("n must be >= 0")
    return rank_posts(posts, by=by, descending=False)[:n]


@dataclass(frozen=True)
class RankedPost:
    rank: int
    post: Post
    engagement_rate: float
    interactions: int


def ranking_table(
    posts: Iterable[Post], by: str = "engagement_rate", *, descending: bool = True
) -> list[RankedPost]:
    """Ranked posts annotated with rank, rate and interaction totals."""
    ranked = rank_posts(posts, by=by, descending=descending)
    return [
        RankedPost(
            rank=index,
            post=post,
            engagement_rate=engagement_rate(post),
            interactions=interactions(post),
        )
        for index, post in enumerate(ranked, start=1)
    ]


def platform_comparison(
    posts: Iterable[Post], by: str = "engagement_rate"
) -> list[AggregateMetrics]:
    """Per-platform aggregates sorted best-first by the chosen dimension.

    ``by`` accepts: engagement_rate (weighted), avg_engagement_rate,
    total_reads, total_followers_gained, total_interactions, post_count.
    Ties break by total_reads desc, then platform name asc.
    """
    allowed = (
        "engagement_rate",
        "avg_engagement_rate",
        "total_reads",
        "total_followers_gained",
        "total_interactions",
        "post_count",
    )
    if by not in allowed:
        raise ValueError(f"unknown comparison dimension: {by!r} (expected one of {', '.join(allowed)})")
    aggregates = list(aggregate_by_platform(posts).values())
    aggregates.sort(key=lambda m: m.key)
    aggregates.sort(key=lambda m: (getattr(m, by), m.total_reads), reverse=True)
    return aggregates


def best_platform(posts: Iterable[Post], by: str = "engagement_rate") -> AggregateMetrics | None:
    """The top platform by the chosen dimension, or None for empty input."""
    comparison = platform_comparison(posts, by=by)
    return comparison[0] if comparison else None
