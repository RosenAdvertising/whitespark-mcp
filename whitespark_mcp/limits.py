"""Bounds shared by Whitespark requests, MCP schemas and workflow guidance."""

FIRST_PAGE = 1
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 100
DEFAULT_RESULT_LIMIT = 500
DEFAULT_RANK_LIMIT = 100
MAX_RESULT_LIMIT = 10_000
MAX_BATCH_SIZE = 25

# A caller-selected page versus a bounded traversal starting on the first page.
SINGLE_PAGE = "PG-A"
ACROSS_PAGES = "PG-B"
