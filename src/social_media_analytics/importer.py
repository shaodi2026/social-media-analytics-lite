"""Import posts from CSV / JSON with Chinese and English header support.

Bad rows never abort the whole import by default: they are collected in
``ImportResult.errors`` together with their line number (CSV: 1-based file
line, header is line 1; JSON: 1-based item index) so the caller can fix the
source data. Pass ``strict=True`` to raise on the first bad row instead.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Union

from .models import Post

# Canonical field -> accepted header aliases (matched case-insensitively,
# surrounding whitespace ignored).
HEADER_ALIASES: dict[str, tuple[str, ...]] = {
    "platform": ("platform", "平台", "channel", "渠道"),
    "published_at": (
        "published_at",
        "publish_time",
        "发布时间",
        "发布日期",
        "时间",
        "date",
        "datetime",
    ),
    "reads": ("reads", "views", "阅读", "阅读量", "播放", "播放量", "impressions", "曝光", "曝光量"),
    "likes": ("likes", "点赞", "点赞数"),
    "comments": ("comments", "评论", "评论数"),
    "shares": ("shares", "转发", "转发数", "分享", "分享数", "reposts"),
    "followers_gained": (
        "followers_gained",
        "follower_gain",
        "new_followers",
        "涨粉",
        "新增粉丝",
        "粉丝增长",
        "涨粉数",
    ),
    "title": ("title", "标题", "内容", "content", "post_title", "帖子标题"),
}

REQUIRED_FIELDS = (
    "platform",
    "published_at",
    "reads",
    "likes",
    "comments",
    "shares",
    "followers_gained",
)

_ALIAS_TO_FIELD: dict[str, str] = {}
for _field, _aliases in HEADER_ALIASES.items():
    for _alias in _aliases:
        _ALIAS_TO_FIELD[_alias.strip().lower()] = _field


@dataclass(frozen=True)
class ImportIssue:
    """One bad row: where it is and why it was rejected."""

    line: int
    message: str
    raw: str = ""

    def __str__(self) -> str:
        return f"line {self.line}: {self.message}"


@dataclass
class ImportResult:
    posts: list[Post] = field(default_factory=list)
    errors: list[ImportIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _canonical_key(key: str) -> str | None:
    return _ALIAS_TO_FIELD.get(str(key).strip().lower())


def _parse_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    text = str(value).strip()
    if not text:
        raise ValueError("published_at is empty")
    # ISO format first (handles 2026-12-01T09:30:00 and offsets).
    iso = text.replace("Z", "+00:00") if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(iso)
        return parsed.replace(tzinfo=None)
    except ValueError:
        pass
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d %H:%M",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y年%m月%d日 %H:%M",
        "%Y年%m月%d日",
    ):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError(f"unparseable datetime: {value!r}")


def _parse_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be an integer, got bool")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if value.is_integer():
            return int(value)
        raise ValueError(f"{field_name} must be an integer, got {value!r}")
    text = str(value).strip().replace(",", "").replace("，", "")
    if text in ("", "-", "--"):
        raise ValueError(f"{field_name} is empty")
    try:
        return int(text)
    except ValueError:
        pass
    try:
        as_float = float(text)
    except ValueError:
        raise ValueError(f"{field_name} must be an integer, got {value!r}") from None
    if as_float.is_integer():
        return int(as_float)
    raise ValueError(f"{field_name} must be an integer, got {value!r}")


def _row_to_post(row: Mapping[str, Any]) -> Post:
    canonical: dict[str, Any] = {}
    for key, value in row.items():
        field_name = _canonical_key(key)
        if field_name is not None and field_name not in canonical:
            canonical[field_name] = value
    missing = [f for f in REQUIRED_FIELDS if f not in canonical]
    if missing:
        raise ValueError(f"missing required field(s): {', '.join(missing)}")
    platform = str(canonical["platform"]).strip()
    if not platform:
        raise ValueError("platform is empty")
    return Post(
        platform=platform,
        published_at=_parse_datetime(canonical["published_at"]),
        reads=_parse_int(canonical["reads"], "reads"),
        likes=_parse_int(canonical["likes"], "likes"),
        comments=_parse_int(canonical["comments"], "comments"),
        shares=_parse_int(canonical["shares"], "shares"),
        followers_gained=_parse_int(canonical["followers_gained"], "followers_gained"),
        title=str(canonical.get("title", "") or "").strip(),
    )


def import_csv(path: Union[str, Path], *, strict: bool = False) -> ImportResult:
    """Import posts from a CSV file (UTF-8, optional BOM).

    The header row may use Chinese or English names (see HEADER_ALIASES).
    Row numbers in errors are 1-based file lines: the header is line 1, so
    the first data row is line 2.
    """
    result = ImportResult()
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            issue = ImportIssue(line=1, message="CSV file has no header row")
            if strict:
                raise ValueError(str(issue))
            result.errors.append(issue)
            return result
        mapped = {_canonical_key(name) for name in reader.fieldnames if name}
        missing = [f for f in REQUIRED_FIELDS if f not in mapped]
        if missing:
            issue = ImportIssue(
                line=1,
                message=f"missing required column(s): {', '.join(missing)}",
            )
            if strict:
                raise ValueError(str(issue))
            result.errors.append(issue)
            return result
        for line_no, row in enumerate(reader, start=2):
            if row is None or all(
                value is None or str(value).strip() == "" for value in row.values()
            ):
                continue
            try:
                result.posts.append(_row_to_post(row))
            except ValueError as exc:
                issue = ImportIssue(line=line_no, message=str(exc), raw=str(row))
                if strict:
                    raise ValueError(str(issue)) from exc
                result.errors.append(issue)
    return result


def import_json(path: Union[str, Path], *, strict: bool = False) -> ImportResult:
    """Import posts from a JSON file.

    Accepts either a top-level list of objects or an object with a
    ``"posts"`` list. Item numbers in errors are 1-based indexes into
    that list.
    """
    with open(path, encoding="utf-8-sig") as handle:
        data = json.load(handle)
    if isinstance(data, dict) and isinstance(data.get("posts"), list):
        items = data["posts"]
    elif isinstance(data, list):
        items = data
    else:
        issue = ImportIssue(
            line=1,
            message='JSON must be a list of objects or {"posts": [...]}',
        )
        if strict:
            raise ValueError(str(issue))
        return ImportResult(errors=[issue])
    return import_records(items, strict=strict)


def import_records(
    records: Iterable[Mapping[str, Any]], *, strict: bool = False
) -> ImportResult:
    """Import posts from an iterable of mappings (dict-like rows)."""
    result = ImportResult()
    for index, record in enumerate(records, start=1):
        if not isinstance(record, Mapping):
            issue = ImportIssue(
                line=index, message=f"record is not an object: {type(record).__name__}"
            )
            if strict:
                raise ValueError(str(issue))
            result.errors.append(issue)
            continue
        try:
            result.posts.append(_row_to_post(record))
        except ValueError as exc:
            issue = ImportIssue(line=index, message=str(exc), raw=str(dict(record)))
            if strict:
                raise ValueError(str(issue)) from exc
            result.errors.append(issue)
    return result


def import_file(path: Union[str, Path], *, strict: bool = False) -> ImportResult:
    """Import by file suffix: .csv or .json."""
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        return import_csv(path, strict=strict)
    if suffix == ".json":
        return import_json(path, strict=strict)
    raise ValueError(f"unsupported file type: {suffix!r} (expected .csv or .json)")
