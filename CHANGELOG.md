# Changelog

## 0.1.0 - 2026-12-09

- Initial release.
- CSV/JSON import with Chinese and English header aliases; bad rows are
  collected with 1-based line numbers instead of aborting the import.
- Engagement-rate metrics: per-post rate, weighted overall rate and mean
  per-post rate, with explicit zero-reads handling (rate 0.0, excluded
  from means).
- Aggregation by platform and by day / ISO week / month.
- Content ranking by engagement rate, reads, followers gained,
  interactions or likes, with deterministic tie-breaking; Top/Bottom
  lists and platform comparison.
- Best posting-time analysis by hour and weekday with minimum-sample
  flagging (样本不足).
- Markdown weekly report: overview, week-over-week changes, platform
  comparison, Top content and timing suggestions.
- Randomized tests cross-checked against an independent brute-force
  reference.
