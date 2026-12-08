"""Best posting-time analysis by hour of day and day of week.

Averages use the mean per-post engagement rate over posts with reads > 0.
Slots with fewer than ``min_samples`` posts are flagged
``sufficient_sample=False`` ("样本不足") and excluded from best-slot picks
unless no slot has enough samples, in which case the best available slots
are returned still flagged as insufficient.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .metrics import engagement_rate
from .models import Post

WEEKDAY_NAMES_ZH = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")
WEEKDAY_NAMES_EN = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)

DEFAULT_MIN_SAMPLES = 3


@dataclass(frozen=True)
class TimingSlot:
    """Aggregated engagement for one hour or weekday bucket."""

    bucket: int  # hour 0-23, or weekday 0-6 (Monday=0)
    label: str
    post_count: int
    valid_count: int  # posts with reads > 0
    avg_engagement_rate: float
    total_reads: int
    total_interactions: int
    sufficient_sample: bool


def _slot(bucket: int, label: str, posts: list[Post], min_samples: int) -> TimingSlot:
    valid = [p for p in posts if p.reads > 0]
    avg = sum(engagement_rate(p) for p in valid) / len(valid) if valid else 0.0
    return TimingSlot(
        bucket=bucket,
        label=label,
        post_count=len(posts),
        valid_count=len(valid),
        avg_engagement_rate=avg,
        total_reads=sum(p.reads for p in posts),
        total_interactions=sum(p.interactions for p in posts),
        sufficient_sample=len(posts) >= min_samples,
    )


def hourly_analysis(
    posts: Iterable[Post], *, min_samples: int = DEFAULT_MIN_SAMPLES
) -> list[TimingSlot]:
    """24 slots (00:00-23:00) in hour order, empty hours included."""
    if min_samples < 1:
        raise ValueError("min_samples must be >= 1")
    buckets: dict[int, list[Post]] = {hour: [] for hour in range(24)}
    for post in posts:
        buckets[post.published_at.hour].append(post)
    return [
        _slot(hour, f"{hour:02d}:00", buckets[hour], min_samples) for hour in range(24)
    ]


def weekday_analysis(
    posts: Iterable[Post], *, min_samples: int = DEFAULT_MIN_SAMPLES, lang: str = "zh"
) -> list[TimingSlot]:
    """7 slots (Monday..Sunday) in weekday order, empty days included."""
    if min_samples < 1:
        raise ValueError("min_samples must be >= 1")
    names = WEEKDAY_NAMES_EN if lang == "en" else WEEKDAY_NAMES_ZH
    buckets: dict[int, list[Post]] = {day: [] for day in range(7)}
    for post in posts:
        buckets[post.published_at.weekday()].append(post)
    return [_slot(day, names[day], buckets[day], min_samples) for day in range(7)]


def _best(slots: list[TimingSlot], top_n: int) -> list[TimingSlot]:
    non_empty = [s for s in slots if s.post_count > 0]
    sufficient = [s for s in non_empty if s.sufficient_sample]
    pool = sufficient if sufficient else non_empty
    pool.sort(key=lambda s: s.bucket)
    pool.sort(
        key=lambda s: (s.avg_engagement_rate, s.total_reads, s.post_count), reverse=True
    )
    return pool[:top_n]


def best_hours(
    posts: Iterable[Post], *, top_n: int = 3, min_samples: int = DEFAULT_MIN_SAMPLES
) -> list[TimingSlot]:
    """Best hours of day by average engagement rate."""
    if top_n < 0:
        raise ValueError("top_n must be >= 0")
    return _best(hourly_analysis(posts, min_samples=min_samples), top_n)


def best_weekdays(
    posts: Iterable[Post],
    *,
    top_n: int = 3,
    min_samples: int = DEFAULT_MIN_SAMPLES,
    lang: str = "zh",
) -> list[TimingSlot]:
    """Best weekdays by average engagement rate."""
    if top_n < 0:
        raise ValueError("top_n must be >= 0")
    return _best(weekday_analysis(posts, min_samples=min_samples, lang=lang), top_n)


@dataclass(frozen=True)
class TimingSuggestion:
    best_hours: tuple[TimingSlot, ...]
    best_weekdays: tuple[TimingSlot, ...]
    reliable: bool  # True when at least one best hour has enough samples
    message: str


def timing_suggestion(
    posts: Iterable[Post], *, top_n: int = 3, min_samples: int = DEFAULT_MIN_SAMPLES
) -> TimingSuggestion:
    """Human-readable best-time suggestion with a reliability flag."""
    post_list = list(posts)
    hours = best_hours(post_list, top_n=top_n, min_samples=min_samples)
    days = best_weekdays(post_list, top_n=top_n, min_samples=min_samples)
    if not post_list:
        return TimingSuggestion(
            best_hours=(),
            best_weekdays=(),
            reliable=False,
            message="暂无数据，无法给出发布时间建议（样本不足）。",
        )
    reliable = any(slot.sufficient_sample for slot in hours)
    hour_text = "、".join(
        f"{slot.label}（平均互动率 {slot.avg_engagement_rate:.2%}，{slot.post_count} 篇"
        + ("" if slot.sufficient_sample else "，样本不足")
        + "）"
        for slot in hours
    )
    day_text = "、".join(
        f"{slot.label}（平均互动率 {slot.avg_engagement_rate:.2%}，{slot.post_count} 篇"
        + ("" if slot.sufficient_sample else "，样本不足")
        + "）"
        for slot in days
    )
    message = f"建议发布时间：{hour_text}；建议发布日：{day_text}。"
    if not reliable:
        message += "注意：各时段样本量均不足，结论仅供参考，建议积累更多数据后复核。"
    return TimingSuggestion(
        best_hours=tuple(hours),
        best_weekdays=tuple(days),
        reliable=reliable,
        message=message,
    )
