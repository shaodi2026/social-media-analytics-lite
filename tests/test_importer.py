import json
import tempfile
import unittest
from pathlib import Path

from social_media_analytics import import_csv, import_file, import_json, import_records


class TestImporterCsv(unittest.TestCase):
    def _write(self, text: str, suffix: str = ".csv") -> Path:
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=suffix, delete=False, encoding="utf-8"
        )
        handle.write(text)
        handle.close()
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        return Path(handle.name)

    def test_english_headers(self):
        path = self._write(
            "platform,published_at,reads,likes,comments,shares,followers_gained,title\n"
            "wechat,2026-12-01 09:30,1000,50,10,5,12,Hello\n"
        )
        result = import_csv(path)
        self.assertTrue(result.ok)
        self.assertEqual(len(result.posts), 1)
        post = result.posts[0]
        self.assertEqual(post.platform, "wechat")
        self.assertEqual(post.reads, 1000)
        self.assertEqual(post.title, "Hello")
        self.assertEqual(post.published_at.hour, 9)

    def test_chinese_headers(self):
        path = self._write(
            "平台,发布时间,阅读量,点赞,评论,转发,涨粉,标题\n"
            "小红书,2026/12/02 20:15,2000,120,30,10,25,教程\n"
        )
        result = import_csv(path)
        self.assertTrue(result.ok)
        post = result.posts[0]
        self.assertEqual(post.platform, "小红书")
        self.assertEqual(post.followers_gained, 25)

    def test_bad_rows_report_line_numbers(self):
        path = self._write(
            "platform,published_at,reads,likes,comments,shares,followers_gained\n"
            "wechat,2026-12-01 09:30,1000,50,10,5,12\n"
            "wechat,not-a-date,1000,50,10,5,12\n"
            "wechat,2026-12-01 10:30,-5,50,10,5,12\n"
            "bilibili,2026-12-01 11:30,abc,50,10,5,12\n"
            "bilibili,2026-12-01 12:30,500,20,2,1,3\n"
        )
        result = import_csv(path)
        self.assertEqual(len(result.posts), 2)
        self.assertEqual([e.line for e in result.errors], [3, 4, 5])

    def test_missing_column_reported_at_line_1(self):
        path = self._write("platform,published_at,reads\nwechat,2026-12-01,100\n")
        result = import_csv(path)
        self.assertEqual(len(result.posts), 0)
        self.assertEqual(result.errors[0].line, 1)
        self.assertIn("missing required column", result.errors[0].message)

    def test_strict_raises(self):
        path = self._write(
            "platform,published_at,reads,likes,comments,shares,followers_gained\n"
            "wechat,bad,100,1,1,1,1\n"
        )
        with self.assertRaises(ValueError):
            import_csv(path, strict=True)

    def test_empty_rows_skipped(self):
        path = self._write(
            "platform,published_at,reads,likes,comments,shares,followers_gained\n"
            "\n"
            "wechat,2026-12-01,100,1,1,1,1\n"
        )
        result = import_csv(path)
        self.assertEqual(len(result.posts), 1)
        self.assertTrue(result.ok)


class TestImporterJson(unittest.TestCase):
    def _write_json(self, payload) -> Path:
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        )
        json.dump(payload, handle, ensure_ascii=False)
        handle.close()
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        return Path(handle.name)

    def test_json_list_with_chinese_keys(self):
        path = self._write_json(
            [
                {
                    "平台": "微博",
                    "发布时间": "2026-12-03T08:00:00",
                    "阅读": 800,
                    "点赞": 40,
                    "评论": 6,
                    "转发": 4,
                    "涨粉": 9,
                }
            ]
        )
        result = import_json(path)
        self.assertTrue(result.ok)
        self.assertEqual(result.posts[0].platform, "微博")

    def test_json_posts_wrapper_and_bad_item_index(self):
        path = self._write_json(
            {
                "posts": [
                    {
                        "platform": "x",
                        "published_at": "2026-12-03",
                        "reads": 10,
                        "likes": 1,
                        "comments": 0,
                        "shares": 0,
                        "followers_gained": 0,
                    },
                    {"platform": "x"},
                ]
            }
        )
        result = import_json(path)
        self.assertEqual(len(result.posts), 1)
        self.assertEqual(result.errors[0].line, 2)

    def test_import_records_and_file_dispatch(self):
        result = import_records(
            [
                {
                    "platform": "wechat",
                    "published_at": "2026-12-01",
                    "reads": "1,200",
                    "likes": 10,
                    "comments": 2,
                    "shares": 1,
                    "followers_gained": 3,
                }
            ]
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.posts[0].reads, 1200)
        with self.assertRaises(ValueError):
            import_file("data.txt")


if __name__ == "__main__":
    unittest.main()
