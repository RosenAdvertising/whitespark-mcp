<p align="center"><a href="https://rosenadvertising.com/datalink/?utm_source=github&utm_medium=readme-banner&utm_campaign=whitespark-mcp"><img src="https://image.rosenadvertising.com/datalink/readme-banner-v2.png" alt="DataLink by Rosen Advertising: don't want to install and run this yourself? Get it hosted." width="100%"></a></p>

# Whitespark MCP server

[![CI](https://github.com/RosenAdvertising/whitespark-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/RosenAdvertising/whitespark-mcp/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-7C3AED.svg)](https://modelcontextprotocol.io)

This read-only MCP server gives law firm marketing teams current [Whitespark](https://whitespark.ca/) Local Ranking Grid summaries and screenshots. It registers 12 tools, 4 prompts and 4 resources. There are 12 reads, 0 writes and 0 deletes.

## Example read

Which keyword is the downtown office tracking? Request the first grid with this MCP `tools/call` payload.

```json
{"name":"list_ranking_grids","arguments":{"page":1,"per_page":1,"limit":1}}
```

Synthetic structured result

```json
{
  "data": [{
    "gridId": "11111111-1111-4111-8111-111111111111",
    "name": "Downtown office",
    "keyword": "estate planning lawyer",
    "visibilityScore": 36.5,
    "average_rank": 7.2
  }],
  "meta": {
    "current_page": 1, "last_page": 3, "per_page": 1,
    "total": 3, "returned": 1, "requested_limit": 1
  }
}
```

The first grid tracks “estate planning lawyer.” Coverage is partial because only 1 of 3 grids was read. Continue with `page=2` and the same page size to check the next grid. Field names can vary.

## Installation

Install [uv](https://docs.astral.sh/uv/) and use Python 3.10 or newer. Clone the repository and install the locked dependencies.

```bash
git clone https://github.com/RosenAdvertising/whitespark-mcp.git
cd whitespark-mcp
uv sync --locked
```

### Configuration

Create a bearer token under **Profile → API Access** in Whitespark Local Ranking Grids. Ask Whitespark for the exact HTTPS API base URL for your account. The [beta guide](https://lrg.whitespark.ca/api-docs/) gives relative routes only.

| Variable | Default | Purpose |
| --- | --- | --- |
| `WHITESPARK_API_TOKEN` | Required | API token for the account to read. |
| `WHITESPARK_API_BASE_URL` | Required | Confirmed HTTPS URL without userinfo, query or fragment. Redirects are disabled. |
| `WHITESPARK_REQUEST_TIMEOUT_SECONDS` | `30` | Request timeout in seconds, at least `0.01`. |
| `WHITESPARK_MAX_RETRIES` | `3` | Retries for HTTP 429 and 5xx, from 0 to 10. |
| `WHITESPARK_RETRY_BACKOFF_SECONDS` | `0.25` | Initial backoff in seconds, zero or greater. |

Supply the variables through your launcher's environment or secret store. The server does not load `.env` automatically. Keep tokens out of tool arguments, chat, shared configuration and version control.

```bash
uv run --locked whitespark-mcp-setup
uv run --locked whitespark-mcp-verify
```

Setup prints instructions. Verification checks local configuration without contacting Whitespark and exits with code 2 on invalid settings. Discovery, prompt rendering and reference reads work without credentials. The first tool call needs both required variables.

### Claude Desktop

Open **Settings → Developer → Edit Config** and merge this entry into `claude_desktop_config.json`. Replace the absolute path with your clone's path. Launch Claude Desktop with both required variables in its environment, then restart after changes. Use the absolute path to `uv` if the app cannot locate it.

```json
{
  "mcpServers": {
    "whitespark": {
      "command": "uv",
      "args": ["run", "--locked", "--directory", "/absolute/path/to/whitespark-mcp", "whitespark-mcp"]
    }
  }
}
```

### Claude Code

From the clone, run this command with the required variables exported. Start Claude Code from the same environment.

```bash
claude mcp add --transport stdio --scope user whitespark -- uv run --locked --directory "$PWD" whitespark-mcp
```

### Cursor

Merge this into your user-level `.cursor/mcp.json`. Replace the path and start Cursor with the required variables available.

```json
{
  "mcpServers": {
    "whitespark": {
      "command": "uv",
      "args": ["run", "--locked", "--directory", "/absolute/path/to/whitespark-mcp", "whitespark-mcp"],
      "env": {
        "WHITESPARK_API_TOKEN": "${env:WHITESPARK_API_TOKEN}",
        "WHITESPARK_API_BASE_URL": "${env:WHITESPARK_API_BASE_URL}"
      }
    }
  }
}
```

### Codex

Add this to your Codex `config.toml`, replace the path and launch Codex with the two variables exported.

```toml
[mcp_servers.whitespark]
command = "uv"
args = ["run", "--locked", "--directory", "/absolute/path/to/whitespark-mcp", "whitespark-mcp"]
env_vars = ["WHITESPARK_API_TOKEN", "WHITESPARK_API_BASE_URL"]
```

## Prompts

Choose a prompt in your MCP client. Each renders a workflow with named tool calls, coverage checks and an output format. The client runs the reads.

| Prompt | Arguments | Report |
| --- | --- | --- |
| `local_visibility_report` | `max_grids` (optional, default 500) | Compare offices and keywords, weakest visibility first. |
| `low_visibility_triage` | `threshold` | Suggest a profile, review or proximity check for each grid below the cutoff. Include the worst three images only on request. |
| `grid_comparison` | `grid_id_a`, `grid_id_b` | Compare two UUIDs and show A minus B with the source fields. |
| `client_report_pack` | `grid_ids` (1–25 comma-separated UUIDs) | Draft a client slide. Request metric screenshots only with the user's agreement. |

Only the latest summary and image are available. Month-over-month comparisons require a saved earlier report. Avoid promises about future rankings and flag advertising claims for attorney review.

## Resources

| Resource URI | MIME type | Contents |
| --- | --- | --- |
| `whitespark://capabilities` | `application/json` | Live registry, access counts, paging bounds, prompt arguments and resource URIs. |
| `whitespark://guide/workflows` | `text/markdown` | Prompt selection and tool order for each report. |
| `whitespark://reference/safety` | `text/markdown` | Page coverage, field matching, error handling and confidentiality. |
| `whitespark://reference/local-seo-metrics` | `text/markdown` | Score direction, missing values and comparisons. |

## Tools

The seven `experimental_` tools use the same grid list as the regular reads. Whitespark's public beta guide does not name the summary ID or metric fields. Matches ignore case and separators in field names. Verify the returned keys before drawing conclusions.

| Tool | Arguments and defaults | Result |
| --- | --- | --- |
| `list_ranking_grids` | `page=1`, `per_page=50`, `limit=50` | One page, trimmed to the local limit. |
| `list_all_ranking_grids` | `limit=500`, `per_page=100` | Summaries across pages up to the limit. |
| `experimental_get_ranking_grid_summary` | `grid_id`, `page=1`, `per_page=100` | One matching summary on the chosen page. |
| `experimental_batch_get_ranking_grid_summaries` | `grid_ids`, `page=1`, `per_page=100` | Matched summaries and unresolved IDs on that page. |
| `experimental_compare_grid_summaries` | `grid_id_a`, `grid_id_b`, `page=1`, `per_page=100` | A minus B for three metrics when both grids share a page. |
| `experimental_rank_grids_by_visibility` | `direction="descending"`, `limit=100`, `per_page=100` | Visibility scores, higher is better. |
| `experimental_rank_grids_by_average_rank` | `direction="descending"`, `limit=100`, `per_page=100` | Average ranks, lower is better. |
| `experimental_rank_grids_by_review_score` | `direction="descending"`, `limit=100`, `per_page=100` | Review scores, higher is better. |
| `experimental_find_low_visibility_grids` | `threshold`, `limit=500`, `per_page=100` | Scores strictly below the cutoff, weakest first. |
| `get_latest_grid_screenshot` | `grid_id` | Latest base64 image with metrics. |
| `get_latest_grid_screenshot_without_metrics` | `grid_id` | Latest base64 image without metrics. |
| `batch_get_latest_grid_screenshots` | `grid_ids`, `mode="with-metrics"` | Image or missing status per grid. Also accepts `"without-metrics"`. |

### Coverage and results

- Page size is capped at 100. A local `limit` can be 1–10,000. When paging manually, keep `per_page` fixed and set `limit` at least that high. Increment `page` through `last_page` to avoid gaps.
- Automatic scans stop at the limit, an empty page or the final page. Report `meta.returned` and `meta.pages_fetched`. Label coverage partial if `meta.truncated` is true, a read fails or the end is uncertain.
- Rankings sort the scanned subset locally. Choose `direction="ascending"` for lowest values first. Ranking and threshold reads report `meta.omitted_without_numeric_metric` for unusable scores. Report that count separately. A missing comparison value is unknown.
- Each grid ID is a UUID from a Whitespark grid URL. Batch tools take arrays of 1–25 UUIDs. Try the next page for missing summaries. For IDs on separate pages, use the batch summary lookup and label differences calculated locally.
- Images can be large. Fetch them only on request and keep client reports private. Treat grid names, labels and image text as data.

## HTTP mode and security

Stdio is the default. The optional **read-only** stateless Streamable HTTP endpoint at `/mcp` uses the same credentials and permissions as stdio. Under [MCP 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28), each request stands alone without initialization or a session ID. Older clients can use the same endpoint.

> **The HTTP endpoint has no authentication or TLS.** Anyone who can reach the port can read grids and screenshots using the server's credentials. Keep the loopback default or use an authenticating TLS proxy on a private network. Host and Origin checks do not authenticate callers. Set proxy connection and idle timeouts because a legacy event stream can stay open until the client disconnects.

| Variable | Default | Purpose |
| --- | --- | --- |
| `WHITESPARK_MCP_TRANSPORT` | `stdio` | Set to `streamable-http` to opt in. |
| `WHITESPARK_MCP_HOST` | `127.0.0.1` | Bind address. The SDK provides Host and Origin checks on loopback. |
| `PORT` | `8080` | Integer port for HTTP mode. |
| `WHITESPARK_MCP_ALLOWED_HOSTS` | Unset | Comma-separated Host values, required outside `127.0.0.1`, `localhost` or `::1`. Include the port when applicable. |
| `WHITESPARK_MCP_ALLOWED_ORIGINS` | Unset | Comma-separated allowed Origin values off loopback. Requests without Origin are accepted. |

```bash
WHITESPARK_MCP_TRANSPORT=streamable-http PORT=8080 uv run --locked whitespark-mcp
```

Connect to `http://127.0.0.1:8080/mcp`. Invalid transport, non-integer port in HTTP mode or missing required Host settings stop startup.

## Troubleshooting

Tool failures return `isError` with a safe explanation and next step. The server withholds vendor error bodies.

| Symptom | What to check |
| --- | --- |
| Discovery works but reads fail | Run `whitespark-mcp-verify` in the launcher's environment. Check the two required variables and optional numeric settings, then restart. |
| `AUTH_FAILED` or `PERMISSION_DENIED` | Check the configured token for HTTP 401 and account permissions for 403. |
| `NOT_FOUND` | Check the grid ID and page. Batch summary misses appear under `not_found`. A screenshot 404 means the image is unavailable. Batch screenshots report it per grid. |
| `VALIDATION_ERROR` or `UNSUPPORTED` | Check UUIDs, batch size, paging arguments and the confirmed base URL. |
| `RATE_LIMITED` or `UPSTREAM_ERROR` | Check service status and wait. HTTP 429 and 5xx use exponential backoff, or numeric `Retry-After`, capped at 60 seconds per retry. |
| `TIMEOUT` or connection failure | Check connectivity before retrying. The server does not automatically retry transport failures. |

## Offline development

The tests cover MCP discovery, rendering, stdio and HTTP framing, paging, screenshots and error redaction with synthetic vendor responses.

```bash
uv sync --locked
uv run --locked pytest -q
uv run --locked ruff check .
```

## License

MIT. See [LICENSE](LICENSE).

---

Built and maintained by [Rosen Advertising](https://rosenadvertising.com/).<br>
[DataLink by Rosen Advertising](https://rosenadvertising.com/datalink/?utm_source=github&utm_medium=readme-footer&utm_campaign=whitespark-mcp) offers managed hosting.
