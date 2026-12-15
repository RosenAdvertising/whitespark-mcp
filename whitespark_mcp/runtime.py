"""Lazy client creation and a safe boundary for MCP tool failures."""

from __future__ import annotations

from typing import Any

import httpx
from mcp import MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError
from mcp.types import INVALID_PARAMS

from whitespark_mcp.client import WhitesparkAPIError, WhitesparkClient
from whitespark_mcp.config import ConfigError, WhitesparkConfig
from whitespark_mcp.paths import validate_path_arguments

CONFIGURATION_HELP = (
    "whitespark is not configured or its configuration is invalid. "
    "Set WHITESPARK_API_TOKEN, WHITESPARK_API_BASE_URL. "
    "Run whitespark-mcp-setup for instructions, then restart the MCP server."
)


class LazyClient:
    """Create a client only on tool use, never during initialize or tools/list."""

    def __init__(self) -> None:
        self._client: WhitesparkClient | None = None

    def __getattr__(self, name: str) -> Any:
        if self._client is None:
            self._client = WhitesparkClient(WhitesparkConfig.from_env())
        return getattr(self._client, name)

    async def __aenter__(self) -> LazyClient:
        return self

    async def __aexit__(self, *_args: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._client is not None:
            close = getattr(self._client, "aclose", None)
            if close is not None:
                await close()
            self._client = None


class GridPageMiss(ValueError):
    """At least one requested identifier could not be matched on this page."""


def safe_error(exc: Exception) -> ToolError:
    """Map error types/status codes; never interpolate exception or vendor text."""
    if isinstance(exc, ConfigError):
        return ToolError(f"VALIDATION_ERROR: {CONFIGURATION_HELP}")
    if isinstance(exc, GridPageMiss):
        return ToolError(
            "NOT_FOUND: Grid missing on this page. Check the next page or verify the grid IDs."
        )
    if isinstance(exc, WhitesparkAPIError):
        messages = {
            401: "AUTH_FAILED: Authentication failed. Check credentials with whitespark-mcp-setup.",
            403: "PERMISSION_DENIED: Access denied. Check account permissions and API scopes.",
            404: "NOT_FOUND: Resource not found. Check the grid ID and account access.",
            405: "UNSUPPORTED: Operation unavailable. Check the API base URL and supported routes.",
            429: "RATE_LIMITED: Rate limit reached. Wait before retrying the read.",
        }
        if exc.status_code in messages:
            return ToolError(messages[exc.status_code])
        if exc.status_code in {400, 422}:
            return ToolError("VALIDATION_ERROR: Request rejected. Check the supplied values.")
        return ToolError(
            "UPSTREAM_ERROR: Service unavailable or request rejected. "
            "Check the API configuration and service status before retrying."
        )
    if isinstance(exc, httpx.TimeoutException):
        return ToolError("TIMEOUT: Request timed out. Check connectivity before retrying.")
    if isinstance(exc, httpx.RequestError):
        return ToolError("UPSTREAM_ERROR: Connection failed. Check connectivity before retrying.")
    if type(exc) is ToolError:
        return exc
    if isinstance(exc, ValueError):
        return ToolError(
            "VALIDATION_ERROR: Invalid tool input or response. "
            "Check the tool schema and supplied values."
        )
    return ToolError(
        "UPSTREAM_ERROR: The read could not be completed. "
        "Check configuration and service availability."
    )


class SafeMCPServer(MCPServer):
    """Translate failures before the SDK logs or returns their private details."""

    async def get_prompt(
        self, name: str, arguments: dict[str, Any] | None = None, context: Any = None
    ) -> Any:
        try:
            return await super().get_prompt(name, arguments, context)
        except ValueError:
            # The SDK wraps validation errors with the raw arguments in the cause.
            raise MCPError(
                INVALID_PARAMS,
                "VALIDATION_ERROR: Invalid prompt or arguments. "
                "Check the prompt name, grid UUIDs and numeric limits in prompts/list.",
            ) from None

    async def call_tool(self, name: str, arguments: dict[str, Any], context: Any = None) -> Any:
        validate_path_arguments(name, arguments)
        try:
            return await super().call_tool(name, arguments, context)
        except UnexpectedToolError as exc:
            raise safe_error(exc.__cause__ or exc) from None
        except ToolError as exc:
            # The SDK wraps deliberate ToolErrors; classify the original typed failure.
            raise safe_error(exc.__cause__ or exc) from None
        except Exception as exc:
            raise safe_error(exc) from None
