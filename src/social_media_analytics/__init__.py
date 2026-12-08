"""social-media-analytics-lite: multi-platform social media analytics.

Zero-dependency Python toolkit to import post data (CSV/JSON, Chinese or
English headers), compute engagement rates, rank content, find the best
posting times and generate Markdown weekly reports.
"""

from .importer import (
    HEADER_ALIASES,
    ImportIssue,
    ImportResult,
    import_csv,
    import_file,
    import_json,
    import_records,
)
from .metrics import (
    AggregateMetrics,
    aggregate,
    aggregate_by_period,
    aggregate_by_platform,
    engagement_rate,
    has_valid_rate,
    interactions,
    period_key,
)
from .models import Post
from .ranking import (
    RankedPost,
    best_platform,
    bottom_posts,
    platform_comparison,
    rank_posts,
    ranking_table,
    top_posts,
)
from .report import generate_weekly_report
from .timing import (
    TimingSlot,
    TimingSuggestion,
    best_hours,
    best_weekdays,
    hourly_analysis,
    timing_suggestion,
    weekday_analysis,
)

__version__ = "0.1.0"

__all__ = [
    "HEADER_ALIASES",
    "AggregateMetrics",
    "ImportIssue",
    "ImportResult",
    "Post",
    "RankedPost",
    "TimingSlot",
    "TimingSuggestion",
    "__version__",
    "aggregate",
    "aggregate_by_period",
    "aggregate_by_platform",
    "best_hours",
    "best_platform",
    "best_weekdays",
    "bottom_posts",
    "engagement_rate",
    "generate_weekly_report",
    "has_valid_rate",
    "hourly_analysis",
    "import_csv",
    "import_file",
    "import_json",
    "import_records",
    "interactions",
    "period_key",
    "platform_comparison",
    "rank_posts",
    "ranking_table",
    "timing_suggestion",
    "top_posts",
    "weekday_analysis",
]
