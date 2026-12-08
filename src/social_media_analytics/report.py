"""Markdown weekly report generation.

The "current week" is the Monday-Sunday week containing the reference
date (by default the latest post). The previous week is the 7 days right
before it. Week-over-week (环比) changes compare the two windows; when
the previous week has no posts the report says so instead of inventing
a percentage.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Iterable

from .metrics import AggregateMetrics, aggregate
from .models import Post
from .ranking import platform_comparison, top_posts
from .timing import timing_suggestion


def _week_window(reference: date) -> tuple[datetime, datetime]:
    monday = reference - timedelta(days=reference.weekday())
    start = datetime.combine(monday, time.min)
    end = start + timedelta(days=7)  # exclusive
    return start, end


def _in_window(post: Post, start: datetime, end: datetime) -> bool:
    return start <= post.published_at < end


def _pct_change(current: float, previous: float) -> str:
    if previous == 0:
        if current == 0:
            return "0.0%（上周为 0）"
        return "新增（上周为 0）"
    change = (current - previous) / abs(previous) * 100
    sign = "+" if change > 0 else ""
    return f"{sign}{change:.1f}%"


def _fmt_rate(rate: float) -> str:
    return f"{rate:.2%}"


def _escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def generate_weekly_report(
    posts: Iterable[Post],
    *,
    reference_date: date | None = None,
    top_n: int = 5,
    title: str = "社媒数据周报",
) -> str:
    """Build a Markdown weekly report from posts of any date range."""
    post_list = sorted(posts, key=lambda p: p.published_at)
    lines: list[str] = [f"# {title}", ""]
    if not post_list:
        lines += [
            "本周暂无数据：未导入任何帖子，无法生成总览、平台对比与时段建议。",
            "",
            "请先用 CSV/JSON 导入帖子数据（字段：平台、发布时间、阅读、点赞、评论、转发、涨粉）后重新生成。",
            "",
        ]
        return "\n".join(lines)

    ref = reference_date or post_list[-1].published_at.date()
    cur_start, cur_end = _week_window(ref)
    prev_start = cur_start - timedelta(days=7)
    current = [p for p in post_list if _in_window(p, cur_start, cur_end)]
    previous = [p for p in post_list if _in_window(p, prev_start, cur_start)]
    cur = aggregate(current, key="current")
    prev = aggregate(previous, key="previous")

    week_label = f"{cur_start.date().isoformat()} 至 {(cur_end - timedelta(days=1)).date().isoformat()}"
    lines += [f"统计周期：{week_label}（周一至周日）", ""]

    # --- 总览 ---
    lines += ["## 总览", ""]
    if current:
        lines += [
            f"- 帖子数：{cur.post_count} 篇",
            f"- 总阅读：{cur.total_reads}",
            f"- 总互动（点赞+评论+转发）：{cur.total_interactions}"
            f"（点赞 {cur.total_likes} / 评论 {cur.total_comments} / 转发 {cur.total_shares}）",
            f"- 整体互动率（总互动/总阅读）：{_fmt_rate(cur.engagement_rate)}",
            f"- 单篇平均互动率：{_fmt_rate(cur.avg_engagement_rate)}",
            f"- 单篇平均阅读：{cur.avg_reads:.1f}",
            f"- 总涨粉：{cur.total_followers_gained}",
            "",
        ]
    else:
        lines += ["本周暂无帖子。", ""]

    # --- 环比变化 ---
    lines += ["## 环比变化（与上周对比）", ""]
    if not previous:
        lines += ["上周暂无数据，无法计算环比；下周起将自动对比。", ""]
    else:
        lines += [
            "| 指标 | 本周 | 上周 | 环比 |",
            "| --- | ---: | ---: | ---: |",
            f"| 帖子数 | {cur.post_count} | {prev.post_count} | {_pct_change(cur.post_count, prev.post_count)} |",
            f"| 总阅读 | {cur.total_reads} | {prev.total_reads} | {_pct_change(cur.total_reads, prev.total_reads)} |",
            f"| 总互动 | {cur.total_interactions} | {prev.total_interactions} | {_pct_change(cur.total_interactions, prev.total_interactions)} |",
            f"| 整体互动率 | {_fmt_rate(cur.engagement_rate)} | {_fmt_rate(prev.engagement_rate)} | {_pct_change(cur.engagement_rate, prev.engagement_rate)} |",
            f"| 总涨粉 | {cur.total_followers_gained} | {prev.total_followers_gained} | {_pct_change(cur.total_followers_gained, prev.total_followers_gained)} |",
            "",
        ]

    # --- 平台对比 ---
    lines += ["## 平台对比", ""]
    comparison = platform_comparison(current) if current else []
    if comparison:
        lines += [
            "| 平台 | 帖子数 | 总阅读 | 总互动 | 互动率 | 平均互动率 | 总涨粉 |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for item in comparison:
            lines.append(
                f"| {_escape_cell(item.key)} | {item.post_count} | {item.total_reads} "
                f"| {item.total_interactions} | {_fmt_rate(item.engagement_rate)} "
                f"| {_fmt_rate(item.avg_engagement_rate)} | {item.total_followers_gained} |"
            )
        lines.append("")
        best = comparison[0]
        lines += [
            f"本周互动率最高的平台是 {best.key}（{_fmt_rate(best.engagement_rate)}，{best.post_count} 篇）。",
            "",
        ]
    else:
        lines += ["本周暂无平台数据。", ""]

    # --- Top 内容 ---
    lines += [f"## Top 内容（按互动率前 {top_n}）", ""]
    tops = top_posts(current, n=top_n, by="engagement_rate") if current else []
    if tops:
        lines += [
            "| 排名 | 标题 | 平台 | 发布时间 | 阅读 | 互动 | 互动率 | 涨粉 |",
            "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: |",
        ]
        from .metrics import engagement_rate, interactions

        for index, post in enumerate(tops, start=1):
            lines.append(
                f"| {index} | {_escape_cell(post.title or '（无标题）')} | {_escape_cell(post.platform)} "
                f"| {post.published_at.strftime('%Y-%m-%d %H:%M')} | {post.reads} "
                f"| {interactions(post)} | {_fmt_rate(engagement_rate(post))} | {post.followers_gained} |"
            )
        lines.append("")
    else:
        lines += ["本周暂无内容可排名。", ""]

    # --- 时段建议 (based on all available history for a stabler signal) ---
    lines += ["## 发布时间建议", ""]
    suggestion = timing_suggestion(post_list)
    lines += [suggestion.message, ""]
    if suggestion.best_hours:
        lines += [
            "| 时段 | 篇数 | 平均互动率 | 样本 |",
            "| --- | ---: | ---: | --- |",
        ]
        for slot in suggestion.best_hours:
            lines.append(
                f"| {slot.label} | {slot.post_count} | {_fmt_rate(slot.avg_engagement_rate)} "
                f"| {'充足' if slot.sufficient_sample else '样本不足'} |"
            )
        lines.append("")
    lines += [
        "说明：互动率 =（点赞+评论+转发）/ 阅读；阅读为 0 的帖子互动率记为 0，"
        "平均互动率只统计阅读大于 0 的帖子。时段结论基于全部历史数据聚合，样本不足的时段仅供参考。",
        "",
    ]
    return "\n".join(lines)
