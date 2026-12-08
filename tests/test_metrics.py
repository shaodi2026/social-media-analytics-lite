import unittest
from datetime import datetime

from social_media_analytics import (
    Post,
    aggregate,
    aggregate_by_period,
    aggregate_by_platform,
    engagement_rate,
    has_valid_rate,
    interactions,
)


def make_post(**overrides) -> Post:
    base = dict(
        platform="wechat",
        published_at=datetime(2026, 12, 1, 9, 0),
        reads=1000,
        likes=50,
        comments=10,
        shares=5,
        followers_gained=12,
        title="t",
    )
    base.update(overrides)
    return Post(**base)


class TestEngagementRate(unittest.TestCase):
    def test_basic_rate(self):
        self.assertAlmostEqual(engagement_rate(make_post()), 65 / 1000)
        self.assertEqual(interactions(make_post()), 65)

    def test_zero_reads_rate_is_zero_and_invalid(self):
        post = make_post(reads=0, likes=3, comments=1, shares=0)
        self.assertEqual(engagement_rate(post), 0.0)
        self.assertFalse(has_valid_rate(post))

    def test_zero_reads_zero_interactions(self):
        post = make_post(reads=0, likes=0, comments=0, shares=0)
        self.assertEqual(engagement_rate(post), 0.0)

    def test_negative_counter_rejected(self):
        with self.assertRaises(ValueError):
            make_post(likes=-1)


class TestAggregation(unittest.TestCase):
    def test_aggregate_weighted_and_mean(self):
        posts = [
            make_post(reads=1000, likes=100, comments=0, shares=0),  # 10%
            make_post(reads=100, likes=1, comments=0, shares=0),  # 1%
            make_post(reads=0, likes=5, comments=0, shares=0),  # invalid rate
        ]
        agg = aggregate(posts)
        self.assertEqual(agg.post_count, 3)
        self.assertEqual(agg.total_reads, 1100)
        self.assertEqual(agg.total_interactions, 106)
        self.assertAlmostEqual(agg.engagement_rate, 106 / 1100)
        # Mean excludes the zero-reads post.
        self.assertAlmostEqual(agg.avg_engagement_rate, (0.10 + 0.01) / 2)

    def test_empty_aggregation(self):
        agg = aggregate([])
        self.assertEqual(agg.post_count, 0)
        self.assertEqual(agg.engagement_rate, 0.0)
        self.assertEqual(agg.avg_engagement_rate, 0.0)

    def test_by_platform_single_platform(self):
        posts = [make_post(), make_post(reads=2000)]
        grouped = aggregate_by_platform(posts)
        self.assertEqual(list(grouped), ["wechat"])
        self.assertEqual(grouped["wechat"].post_count, 2)

    def test_by_period_week_and_month(self):
        posts = [
            make_post(published_at=datetime(2026, 12, 1, 9)),  # Tue, 2026-W49
            make_post(published_at=datetime(2026, 12, 7, 9)),  # Mon, 2026-W50
            make_post(published_at=datetime(2027, 1, 1, 9)),
        ]
        weekly = aggregate_by_period(posts, "week")
        self.assertEqual(sum(m.post_count for m in weekly.values()), 3)
        self.assertIn("2026-W49", weekly)
        monthly = aggregate_by_period(posts, "month")
        self.assertEqual(monthly["2026-12"].post_count, 2)
        with self.assertRaises(ValueError):
            aggregate_by_period(posts, "year")


if __name__ == "__main__":
    unittest.main()
