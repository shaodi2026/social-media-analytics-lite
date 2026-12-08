import unittest
from datetime import datetime

from social_media_analytics import (
    Post,
    best_hours,
    best_weekdays,
    hourly_analysis,
    timing_suggestion,
    weekday_analysis,
)


def make_post(hour, likes, reads=1000, day=1):
    return Post(
        platform="wechat",
        published_at=datetime(2026, 12, day, hour, 0),
        reads=reads,
        likes=likes,
        comments=0,
        shares=0,
        followers_gained=0,
        title=f"h{hour}",
    )


class TestTiming(unittest.TestCase):
    def test_hourly_analysis_shape_and_average(self):
        posts = [make_post(9, 100), make_post(9, 300), make_post(20, 10)]
        slots = hourly_analysis(posts, min_samples=2)
        self.assertEqual(len(slots), 24)
        nine = slots[9]
        self.assertEqual(nine.post_count, 2)
        self.assertAlmostEqual(nine.avg_engagement_rate, (0.10 + 0.30) / 2)
        self.assertTrue(nine.sufficient_sample)
        self.assertFalse(slots[20].sufficient_sample)
        self.assertEqual(slots[3].post_count, 0)

    def test_zero_reads_excluded_from_average(self):
        posts = [make_post(9, 100), make_post(9, 50, reads=0)]
        slot = hourly_analysis(posts)[9]
        self.assertEqual(slot.valid_count, 1)
        self.assertAlmostEqual(slot.avg_engagement_rate, 0.10)

    def test_best_hours_prefers_sufficient_samples(self):
        posts = (
            [make_post(9, 100) for _ in range(3)]  # 10%, 3 samples
            + [make_post(23, 900)]  # 90% but only 1 sample
        )
        best = best_hours(posts, top_n=1, min_samples=3)
        self.assertEqual(best[0].bucket, 9)
        self.assertTrue(best[0].sufficient_sample)

    def test_best_hours_falls_back_when_all_insufficient(self):
        posts = [make_post(9, 100), make_post(20, 500)]
        best = best_hours(posts, top_n=1, min_samples=3)
        self.assertEqual(best[0].bucket, 20)
        self.assertFalse(best[0].sufficient_sample)

    def test_weekday_analysis(self):
        # 2026-12-01 is a Tuesday (weekday() == 1).
        posts = [make_post(9, 100, day=1), make_post(9, 200, day=1)]
        slots = weekday_analysis(posts)
        self.assertEqual(len(slots), 7)
        self.assertEqual(slots[1].post_count, 2)
        self.assertEqual(slots[1].label, "周二")
        self.assertEqual(best_weekdays(posts, top_n=1)[0].bucket, 1)

    def test_suggestion_empty_and_insufficient(self):
        empty = timing_suggestion([])
        self.assertFalse(empty.reliable)
        self.assertIn("样本不足", empty.message)

        sparse = timing_suggestion([make_post(9, 100)])
        self.assertFalse(sparse.reliable)
        self.assertIn("样本不足", sparse.message)

    def test_suggestion_reliable(self):
        posts = [make_post(9, 100, day=1), make_post(9, 120, day=2), make_post(9, 80, day=3)]
        suggestion = timing_suggestion(posts, min_samples=3)
        self.assertTrue(suggestion.reliable)
        self.assertIn("09:00", suggestion.message)


if __name__ == "__main__":
    unittest.main()
