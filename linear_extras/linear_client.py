"""GraphQL client for Linear's API.

Posts queries/mutations to https://api.linear.app/graphql with bearer-less PAT
auth (Linear's PAT convention: bare token, no "Bearer" prefix).
"""
from __future__ import annotations

import json
import os
import ssl
import urllib.error
import urllib.request
from pathlib import Path

LINEAR_GRAPHQL = "https://api.linear.app/graphql"
HTTP_TIMEOUT_SECONDS = 10
ENV_FILE_PATH = Path.home() / ".claude" / ".env"
ENV_VAR_NAME = "LINEAR_PAT_WRITE"


class LinearGraphQLError(RuntimeError):
    """Raised when Linear returns 200 with an `errors` payload."""


class LinearClientError(RuntimeError):
    """Raised on auth misconfiguration or transport failures."""


def _ssl_context() -> ssl.SSLContext | None:
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return None


def _load_pat_from_env_file(path: Path | None = None) -> str | None:
    """Parse LINEAR_PAT_WRITE from ~/.claude/.env, mirroring the Mac hook's pattern.

    Claude Code's MCP launch path doesn't always export shell env vars to the
    spawned subprocess, so file-based loading is the durable surface. Returns
    None if the file is missing or the var isn't present.
    """
    # Resolve at call time so monkeypatching ENV_FILE_PATH in tests works.
    path = path if path is not None else ENV_FILE_PATH
    if not path.exists():
        return None
    try:
        for line in path.read_text().splitlines():
            stripped = line.strip()
            if not stripped.startswith(f"{ENV_VAR_NAME}="):
                continue
            value = stripped.split("=", 1)[1].strip()
            if len(value) >= 2 and value[0] in "\"'" and value[0] == value[-1]:
                value = value[1:-1]
            return value or None
    except OSError:
        # Permission denied / FS error — surface as missing rather than crashing
        # at import. The constructor's loud raise will catch it.
        return None
    return None


class LinearClient:
    def __init__(self, token: str | None = None) -> None:
        self.token = token or os.environ.get(ENV_VAR_NAME) or _load_pat_from_env_file()
        if not self.token:
            raise LinearClientError(
                f"{ENV_VAR_NAME} not set in environment or {ENV_FILE_PATH}. "
                "Mint a write-scope Personal API Token at "
                "https://linear.app/settings/account/security and add it to ~/.claude/.env "
                f"as `{ENV_VAR_NAME}=lin_api_...`."
            )

    def call(self, query: str, variables: dict | None = None) -> dict:
        """POST a GraphQL query/mutation. Returns the `data` payload.

        Raises LinearGraphQLError on `errors` payload, LinearClientError on transport failures.
        """
        payload = json.dumps({"query": query, "variables": variables or {}}).encode()
        # Linear PAT convention: bare token, no "Bearer" prefix.
        req = urllib.request.Request(
            LINEAR_GRAPHQL,
            data=payload,
            headers={
                "Authorization": self.token,
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_SECONDS, context=_ssl_context()) as resp:
                body = json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            # Linear puts the actual diagnostic (e.g. "Invalid scope: read required")
            # in the response body, NOT the status line. Surface it.
            try:
                detail = exc.read().decode("utf-8", errors="replace")
            except Exception:
                detail = "<no body>"
            raise LinearClientError(
                f"Linear API request failed: HTTP {exc.code} {exc.reason} — {detail}"
            ) from exc
        except urllib.error.URLError as exc:
            raise LinearClientError(f"Linear API request failed: {exc}") from exc

        if body.get("errors"):
            raise LinearGraphQLError(body["errors"])
        return body.get("data") or {}
