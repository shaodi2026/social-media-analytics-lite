import unittest
from datetime import datetime

from social_media_analytics import (
    Post,
    best_platform,
    bottom_posts,
    platform_comparison,
    rank_posts,
    ranking_table,
    top_posts,
)


def make_post(title, reads, likes, platform="wechat", followers=0, day=1):
    return Post(
        platform=platform,
        published_at=datetime(2026, 12, day, 9, 0),
        reads=reads,
        likes=likes,
        comments=0,
        shares=0,
        followers_gained=followers,
        title=title,
    )


class TestRanking(unittest.TestCase):
    def setUp(self):
        self.posts = [
            make_post("low-rate-big", reads=10000, likes=100),  # 1%
            make_post("high-rate", reads=1000, likes=200, followers=50),  # 20%
            make_post("mid", reads=2000, likes=100, followers=5),  # 5%
            make_post("zero-reads", reads=0, likes=0),
        ]

    def test_rank_by_engagement_rate(self):
        ranked = rank_posts(self.posts, by="engagement_rate")
        self.assertEqual(
            [p.title for p in ranked],
            ["high-rate", "mid", "low-rate-big", "zero-reads"],
        )

    def test_rank_by_reads_and_followers(self):
        self.assertEqual(top_posts(self.posts, 1, by="reads")[0].title, "low-rate-big")
        self.assertEqual(
            top_posts(self.posts, 1, by="followers_gained")[0].title, "high-rate"
        )

    def test_bottom_posts_weakest_first(self):
        bottom = bottom_posts(self.posts, 2, by="engagement_rate")
        self.assertEqual([p.title for p in bottom], ["zero-reads", "low-rate-big"])

    def test_top_n_larger_than_data_and_zero(self):
        self.assertEqual(len(top_posts(self.posts, 99)), 4)
        self.assertEqual(top_posts(self.posts, 0), [])
        with self.assertRaises(ValueError):
            top_posts(self.posts, -1)

    def test_empty_and_bad_dimension(self):
        self.assertEqual(rank_posts([], by="reads"), [])
        with self.assertRaises(ValueError):
            rank_posts(self.posts, by="bogus")
        with self.assertRaises(ValueError):
            rank_posts([], by="bogus")

    def test_ranking_table_annotations(self):
        table = ranking_table(self.posts, by="engagement_rate")
        self.assertEqual(table[0].rank, 1)
        self.assertAlmostEqual(table[0].engagement_rate, 0.20)
        self.assertEqual(table[0].interactions, 200)

    def test_tie_breaker_prefers_more_reads(self):
        a = make_post("a-small", reads=100, likes=10)  # 10%
        b = make_post("b-big", reads=1000, likes=100)  # 10%
        ranked = rank_posts([a, b], by="engagement_rate")
        self.assertEqual(ranked[0].title, "b-big")


class TestPlatformComparison(unittest.TestCase):
    def test_comparison_order_and_best(self):
        posts = [
            make_post("w1", reads=1000, likes=50, platform="wechat"),
            make_post("x1", reads=1000, likes=200, platform="xiaohongshu"),
            make_post("x2", reads=1000, likes=100, platform="xiaohongshu"),
        ]
        comparison = platform_comparison(posts)
        self.assertEqual([m.key for m in comparison], ["xiaohongshu", "wechat"])
        self.assertEqual(best_platform(posts).key, "xiaohongshu")
        self.assertIsNone(best_platform([]))
        with self.assertRaises(ValueError):
            platform_comparison(posts, by="nope")


if __name__ == "__main__":
    unittest.main()
