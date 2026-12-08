import unittest
from datetime import datetime

from social_media_analytics import Post, generate_weekly_report


def make_post(day, reads, likes, platform="wechat", title="帖子", followers=1, hour=9):
    return Post(
        platform=platform,
        published_at=datetime(2026, 12, day, hour, 0),
        reads=reads,
        likes=likes,
        comments=0,
        shares=0,
        followers_gained=followers,
        title=title,
    )


class TestWeeklyReport(unittest.TestCase):
    def test_empty_report(self):
        report = generate_weekly_report([])
        self.assertIn("暂无数据", report)

    def test_report_sections_and_wow(self):
        # Week of 2026-11-30 (Mon) .. 2026-12-06 is "current" when the
        # latest post is 2026-12-02; previous week is 2026-11-23..29.
        previous = [
            Post("wechat", datetime(2026, 11, 25, 9), 1000, 50, 0, 0, 5, "上周帖")
        ]
        current = [
            make_post(1, 2000, 200, title="本周爆款"),
            make_post(2, 1000, 50, platform="xiaohongshu", title="小红书帖"),
        ]
        report = generate_weekly_report(previous + current)
        for section in ("## 总览", "## 环比变化", "## 平台对比", "## Top 内容", "## 发布时间建议"):
            self.assertIn(section, report)
        self.assertIn("本周爆款", report)
        # Total reads 3000 vs 1000 => +200.0%
        self.assertIn("+200.0%", report)
        self.assertIn("2026-11-30 至 2026-12-06", report)

    def test_no_previous_week(self):
        report = generate_weekly_report([make_post(1, 1000, 100)])
        self.assertIn("上周暂无数据", report)

    def test_single_platform_report(self):
        posts = [make_post(1, 1000, 100), make_post(2, 500, 10)]
        report = generate_weekly_report(posts)
        self.assertIn("| wechat | 2 | 1500 |", report)

    def test_title_pipe_escaped(self):
        report = generate_weekly_report([make_post(1, 1000, 100, title="a|b")])
        self.assertIn("a\\|b", report)


if __name__ == "__main__":
    unittest.main()
