"""Tests for the GraphQL client — mocked transport, no live Linear calls."""
from __future__ import annotations

import io
import json
from unittest.mock import patch

import pytest

from linear_extras.linear_client import LinearClient, LinearClientError, LinearGraphQLError


def test_missing_token_raises_loudly(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    """Auth misconfiguration must fail loudly at startup, not silently mid-request."""
    monkeypatch.delenv("LINEAR_PAT_WRITE", raising=False)
    monkeypatch.setattr("linear_extras.linear_client.ENV_FILE_PATH", tmp_path / "missing.env")
    with pytest.raises(LinearClientError) as exc:
        LinearClient()
    # The error message must point to where the token is configured, not just
    # "missing" — saves the next debugger a search.
    assert "LINEAR_PAT_WRITE" in str(exc.value)
    assert "linear.app/settings" in str(exc.value)


def test_explicit_token_overrides_env(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.delenv("LINEAR_PAT_WRITE", raising=False)
    monkeypatch.setattr("linear_extras.linear_client.ENV_FILE_PATH", tmp_path / "missing.env")
    client = LinearClient(token="lin_api_test")
    assert client.token == "lin_api_test"


def test_loads_token_from_env_file_when_var_unset(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    """Claude Code's MCP launch path may not export shell env vars; ~/.claude/.env is the durable fallback."""
    monkeypatch.delenv("LINEAR_PAT_WRITE", raising=False)
    env_file = tmp_path / "claude.env"
    env_file.write_text(
        "# A comment\n"
        "LINEAR_PAT=lin_api_read_only\n"
        'LINEAR_PAT_WRITE="lin_api_from_file"\n'
        "OTHER_VAR=ignore_me\n"
    )
    monkeypatch.setattr("linear_extras.linear_client.ENV_FILE_PATH", env_file)
    client = LinearClient()
    assert client.token == "lin_api_from_file"


def test_env_var_wins_over_env_file(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    """If both are set, the explicit env var takes precedence — useful for ad-hoc overrides."""
    env_file = tmp_path / "claude.env"
    env_file.write_text("LINEAR_PAT_WRITE=from_file\n")
    monkeypatch.setattr("linear_extras.linear_client.ENV_FILE_PATH", env_file)
    monkeypatch.setenv("LINEAR_PAT_WRITE", "from_env")
    client = LinearClient()
    assert client.token == "from_env"


def _mock_response(payload: dict) -> io.BytesIO:
    """Build a fake urllib response object."""
    body = json.dumps(payload).encode()
    fake = io.BytesIO(body)
    fake.__enter__ = lambda self: fake  # type: ignore[method-assign]
    fake.__exit__ = lambda self, *a: None  # type: ignore[method-assign]
    return fake


def test_call_returns_data_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LINEAR_PAT_WRITE", "lin_api_test")
    client = LinearClient()
    with patch("urllib.request.urlopen", return_value=_mock_response({"data": {"hello": "world"}})):
        data = client.call("query { hello }")
    assert data == {"hello": "world"}


def test_call_raises_on_graphql_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    """Linear returns 200 + errors payload — must raise, not return empty data silently."""
    monkeypatch.setenv("LINEAR_PAT_WRITE", "lin_api_test")
    client = LinearClient()
    response = _mock_response({"errors": [{"message": "Token rejected"}]})
    with patch("urllib.request.urlopen", return_value=response):
        with pytest.raises(LinearGraphQLError) as exc:
            client.call("query { hello }")
    assert "Token rejected" in str(exc.value)


def test_call_surfaces_http_error_body(monkeypatch: pytest.MonkeyPatch) -> None:
    """Linear puts the actual diagnostic in the HTTPError body, not the status line.
    Bare urllib.HTTPError messages drop the body — ours must include it."""
    import urllib.error

    monkeypatch.setenv("LINEAR_PAT_WRITE", "lin_api_test")
    client = LinearClient()
    body = b'{"errors":[{"message":"Invalid scope: `read` required"}]}'
    err = urllib.error.HTTPError(
        url="https://api.linear.app/graphql",
        code=400,
        msg="Bad Request",
        hdrs=None,  # type: ignore[arg-type]
        fp=io.BytesIO(body),
    )
    with patch("urllib.request.urlopen", side_effect=err):
        with pytest.raises(LinearClientError) as exc:
            client.call("query { hello }")
    msg = str(exc.value)
    assert "HTTP 400" in msg
    assert "Invalid scope" in msg, f"response body must be in error message, got: {msg}"


def test_call_uses_bare_pat_no_bearer(monkeypatch: pytest.MonkeyPatch) -> None:
    """Linear PAT convention: bare token, no 'Bearer' prefix."""
    monkeypatch.setenv("LINEAR_PAT_WRITE", "lin_api_test")
    client = LinearClient()
    captured: dict = {}

    def fake_urlopen(req, *_args, **_kwargs):  # type: ignore[no-untyped-def]
        captured["headers"] = dict(req.header_items())
        return _mock_response({"data": {}})

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        client.call("query { hello }")

    auth = captured["headers"].get("Authorization")
    assert auth == "lin_api_test", f"expected bare PAT, got {auth!r}"
    assert not auth.startswith("Bearer "), "PAT must not have Bearer prefix"
