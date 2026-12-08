"""End-to-end demo: import a CSV, rank content, find best times, report.

Run from the repository root:
    PYTHONPATH=src python3 examples/demo.py
"""

import tempfile
from pathlib import Path

from social_media_analytics import (
    generate_weekly_report,
    import_csv,
    platform_comparison,
    timing_suggestion,
    top_posts,
)

SAMPLE_CSV = """平台,发布时间,阅读量,点赞,评论,转发,涨粉,标题
微信公众号,2026-11-25 09:00,5000,180,25,12,20,上周教程复盘
微信公众号,2026-12-01 09:00,8000,420,60,35,48,新功能实测教程
小红书,2026-12-01 20:30,12000,900,150,80,120,三分钟学会排版
小红书,2026-12-02 20:15,9000,540,90,40,65,配色避坑清单
微信公众号,2026-12-02 09:30,6000,210,30,15,22,工具横向对比
B站,2026-12-03 19:00,20000,1100,220,90,150,完整实操演示
B站,2026-12-04 12:00,3000,60,8,3,5,午间随手拍
微信公众号,2026-12-05 09:00,0,0,0,0,0,未推送的草稿
小红书,2026-12-05 20:45,15000,1200,200,110,180,爆款标题拆解
微信公众号,2026-12-06 09:15,7000,350,45,20,30,周末复盘清单
"""


def main() -> None:
    with tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, encoding="utf-8"
    ) as handle:
        handle.write(SAMPLE_CSV)
        csv_path = Path(handle.name)

    result = import_csv(csv_path)
    print(f"导入完成：{len(result.posts)} 篇帖子，{len(result.errors)} 行错误")
    for error in result.errors:
        print(f"  第 {error.line} 行：{error.message}")

    print("\n平台对比（按互动率）：")
    for item in platform_comparison(result.posts):
        print(
            f"  {item.key}：{item.post_count} 篇，阅读 {item.total_reads}，"
            f"互动率 {item.engagement_rate:.2%}，涨粉 {item.total_followers_gained}"
        )

    print("\nTop 3 内容（按互动率）：")
    for rank, post in enumerate(top_posts(result.posts, n=3), start=1):
        rate = (post.likes + post.comments + post.shares) / post.reads if post.reads else 0.0
        print(f"  {rank}. {post.title}（{post.platform}）互动率 {rate:.2%}，阅读 {post.reads}")

    suggestion = timing_suggestion(result.posts)
    print(f"\n发布时间建议：{suggestion.message}")

    print("\n--- 周报预览（前 20 行）---")
    report = generate_weekly_report(result.posts)
    for line in report.splitlines()[:20]:
        print(line)


if __name__ == "__main__":
    main()
