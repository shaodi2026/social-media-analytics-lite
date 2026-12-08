"""Randomized cross-checks against an independent brute-force reference.

The reference implementations below deliberately avoid calling the library
functions under test: rates, rankings and timing buckets are recomputed
with plain loops so a bug in the library cannot hide in the oracle.
"""

import random
import unittest
from datetime import datetime, timedelta

from social_media_analytics import (
    Post,
    aggregate,
    aggregate_by_platform,
    best_hours,
    engagement_rate,
    hourly_analysis,
    platform_comparison,
    rank_posts,
)

PLATFORMS = ("wechat", "xiaohongshu", "bilibili", "weibo")


def random_posts(rng: random.Random, count: int) -> list[Post]:
    posts = []
    base = datetime(2026, 11, 1, 0, 0)
    for index in range(count):
        reads = rng.choice([0, 0, 10, 100, 500, 1000, 5000, 20000])
        posts.append(
            Post(
                platform=rng.choice(PLATFORMS),
                published_at=base + timedelta(
                    days=rng.randrange(0, 40),
                    hours=rng.randrange(0, 24),
                    minutes=rng.choice([0, 15, 30, 45]),
                ),
                reads=reads,
                likes=rng.randrange(0, 500),
                comments=rng.randrange(0, 100),
                shares=rng.randrange(0, 80),
                followers_gained=rng.randrange(-5, 60),
                title=f"post-{index:03d}",
            )
        )
    return posts


def ref_rate(post: Post) -> float:
    if post.reads == 0:
        return 0.0
    return (post.likes + post.comments + post.shares) / post.reads


class TestRandomized(unittest.TestCase):
    def test_engagement_rate_matches_reference(self):
        rng = random.Random(20261209)
        for _ in range(5):
            for post in random_posts(rng, 60):
                self.assertAlmostEqual(engagement_rate(post), ref_rate(post))

    def test_aggregate_matches_reference(self):
        rng = random.Random(42)
        posts = random_posts(rng, 120)
        agg = aggregate(posts)
        total_reads = sum(p.reads for p in posts)
        total_inter = sum(p.likes + p.comments + p.shares for p in posts)
        valid = [ref_rate(p) for p in posts if p.reads > 0]
        self.assertEqual(agg.total_reads, total_reads)
        self.assertEqual(agg.total_interactions, total_inter)
        self.assertEqual(
            agg.total_followers_gained, sum(p.followers_gained for p in posts)
        )
        self.assertAlmostEqual(
            agg.engagement_rate, total_inter / total_reads if total_reads else 0.0
        )
        self.assertAlmostEqual(
            agg.avg_engagement_rate, sum(valid) / len(valid) if valid else 0.0
        )

    def test_platform_aggregation_matches_reference(self):
        rng = random.Random(7)
        posts = random_posts(rng, 150)
        grouped = aggregate_by_platform(posts)
        for platform in PLATFORMS:
            subset = [p for p in posts if p.platform == platform]
            if not subset:
                self.assertNotIn(platform, grouped)
                continue
            expected_reads = sum(p.reads for p in subset)
            self.assertEqual(grouped[platform].post_count, len(subset))
            self.assertEqual(grouped[platform].total_reads, expected_reads)

    def test_ranking_order_matches_reference(self):
        rng = random.Random(99)
        posts = random_posts(rng, 80)
        ranked = rank_posts(posts, by="engagement_rate")
        # Reference: sort by (rate, reads, timestamp) desc, title/platform asc tie-break.
        expected = sorted(posts, key=lambda p: (p.title, p.platform))
        expected.sort(
            key=lambda p: (ref_rate(p), p.reads, p.published_at.timestamp()),
            reverse=True,
        )
        self.assertEqual(
            [p.title for p in ranked], [p.title for p in expected]
        )
        # Pairwise sanity: rates are non-increasing.
        rates = [ref_rate(p) for p in ranked]
        self.assertEqual(rates, sorted(rates, reverse=True))

    def test_hourly_aggregation_matches_reference(self):
        rng = random.Random(1234)
        posts = random_posts(rng, 200)
        slots = hourly_analysis(posts, min_samples=3)
        for hour in range(24):
            subset = [p for p in posts if p.published_at.hour == hour]
            valid = [ref_rate(p) for p in subset if p.reads > 0]
            expected_avg = sum(valid) / len(valid) if valid else 0.0
            self.assertEqual(slots[hour].post_count, len(subset))
            self.assertAlmostEqual(slots[hour].avg_engagement_rate, expected_avg)
            self.assertEqual(
                slots[hour].sufficient_sample, len(subset) >= 3
            )

    def test_best_hours_and_platform_comparison_are_consistent(self):
        rng = random.Random(555)
        posts = random_posts(rng, 200)
        best = best_hours(posts, top_n=3, min_samples=3)
        sufficient = [
            s for s in hourly_analysis(posts, min_samples=3) if s.sufficient_sample
        ]
        if sufficient:
            expected_top = max(s.avg_engagement_rate for s in sufficient)
            self.assertAlmostEqual(best[0].avg_engagement_rate, expected_top)
            self.assertTrue(all(s.sufficient_sample for s in best))
        comparison = platform_comparison(posts)
        rates = [m.engagement_rate for m in comparison]
        self.assertEqual(rates, sorted(rates, reverse=True))

    def test_boundary_empty_single_platform_all_zero_reads(self):
        self.assertEqual(rank_posts([], by="reads"), [])
        self.assertEqual(hourly_analysis([])[0].post_count, 0)

        single = random_posts(random.Random(1), 10)
        single = [
            Post("only", p.published_at, p.reads, p.likes, p.comments, p.shares,
                 p.followers_gained, p.title)
            for p in single
        ]
        self.assertEqual(list(aggregate_by_platform(single)), ["only"])

        zero_reads = [
            Post("wechat", datetime(2026, 12, 1, h), 0, 5, 1, 1, 0, f"z{h}")
            for h in range(4)
        ]
        agg = aggregate(zero_reads)
        self.assertEqual(agg.engagement_rate, 0.0)
        self.assertEqual(agg.avg_engagement_rate, 0.0)
        self.assertEqual(agg.total_interactions, 28)


if __name__ == "__main__":
    unittest.main()
