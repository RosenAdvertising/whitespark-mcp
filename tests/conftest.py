"""Shared pytest configuration and offline MCP contract adapter."""

from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from mcp import Client

from whitespark_mcp import limits
from whitespark_mcp.client import WhitesparkClient
from whitespark_mcp.config import WhitesparkConfig
from whitespark_mcp.server import create_server


@pytest.fixture
def anyio_backend() -> str:
    """Run asynchronous tests on asyncio only."""
    return "asyncio"


def _expected_metadata(name: str) -> dict[str, Any]:
    """Describe the expected paging policy independently of the resource and schemas."""
    if "screenshot" in name:
        return {"group": "screenshots", "pagination": None}

    page_size = limits.DEFAULT_PAGE_SIZE if name == "list_ranking_grids" else limits.MAX_PAGE_SIZE
    bounds = {"per_page": {"default": page_size, "maximum": limits.MAX_PAGE_SIZE}}
    if name in {
        "list_ranking_grids",
        "experimental_get_ranking_grid_summary",
        "experimental_batch_get_ranking_grid_summaries",
        "experimental_compare_grid_summaries",
    }:
        paging = limits.SINGLE_PAGE
        bounds["page"] = {"default": limits.FIRST_PAGE}
        if name == "list_ranking_grids":
            bounds["limit"] = {"default": page_size, "maximum": limits.MAX_RESULT_LIMIT}
    else:
        paging = limits.ACROSS_PAGES
        default = (
            limits.DEFAULT_RANK_LIMIT
            if name.startswith("experimental_rank_")
            else limits.DEFAULT_RESULT_LIMIT
        )
        bounds["limit"] = {"default": default, "maximum": limits.MAX_RESULT_LIMIT}
    return {"group": "grids", "pagination": {"class": paging, "parameters": bounds}}


@pytest.fixture
def gold_adapter():
    """Exercise production discovery, rendering, vendor errors and stdio without a network."""
    first = "11111111-1111-4111-8111-111111111111"
    second = "22222222-2222-4222-8222-222222222222"
    statuses = {
        "AUTH_FAILED": 401,
        "PERMISSION_DENIED": 403,
        "NOT_FOUND": 404,
        "VALIDATION_ERROR": 422,
        "RATE_LIMITED": 429,
        "UPSTREAM_ERROR": 503,
        "UNSUPPORTED": 405,
    }

    @asynccontextmanager
    async def factory(contract):
        mutations = []
        requests = []
        failure = None
        detail = ""

        def vendor(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            if request.method != "GET":
                mutations.append(request)
            assert failure is not None, "Discovery and prompt rendering must stay offline"
            if failure == "TIMEOUT":
                raise httpx.ReadTimeout(detail, request=request)
            return httpx.Response(statuses[failure], json={"message": detail})

        config = WhitesparkConfig(
            api_token="synthetic", api_base_url="https://api.example.test", max_retries=0
        )
        async with httpx.AsyncClient(transport=httpx.MockTransport(vendor)) as http:
            server = create_server(client=WhitesparkClient(config, http_client=http))
            async with Client(server) as client:

                async def error_probe(code, marker):
                    nonlocal failure, detail
                    failure, detail = code, marker
                    before = len(requests)
                    result = await client.call_tool("list_ranking_grids", {})
                    assert result.is_error and len(requests) == before + 1
                    assert not mutations
                    return result.content[0].text

                yield SimpleNamespace(
                    server=server,
                    client=client,
                    metadata={
                        t.name: _expected_metadata(t.name) for t in await server.list_tools()
                    },
                    prompt_samples={
                        "local_visibility_report": {"max_grids": "125"},
                        "low_visibility_triage": {"threshold": "45.5"},
                        "grid_comparison": {"grid_id_a": first, "grid_id_b": second},
                        "client_report_pack": {"grid_ids": f"{first}, {second}"},
                    },
                    tool_samples={},
                    mutations=mutations,
                    error_probe=error_probe,
                )

    return factory
