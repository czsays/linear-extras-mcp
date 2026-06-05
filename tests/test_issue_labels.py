"""Tests for issue label management tools — mocked transport."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from linear_extras.tools.issue_labels import (
    delete_issue_label,
    retire_issue_label,
    update_issue_label,
)


def test_update_issue_label_requires_at_least_one_field() -> None:
    """Empty update is a programming error — surface it instead of sending a no-op mutation."""
    client = MagicMock()
    with pytest.raises(ValueError):
        update_issue_label(client, "label-id")


def test_update_issue_label_passes_only_set_fields() -> None:
    client = MagicMock()
    client.call.return_value = {
        "issueLabelUpdate": {
            "success": True,
            "issueLabel": {"id": "l1", "name": "renamed"},
        }
    }
    update_issue_label(client, "l1", name="renamed", color="#fff")
    variables = client.call.call_args[0][1]
    assert variables["id"] == "l1"
    assert variables["input"] == {"name": "renamed", "color": "#fff"}


def test_delete_issue_label() -> None:
    client = MagicMock()
    client.call.return_value = {
        "issueLabelDelete": {"success": True, "entity": {"id": "l1"}}
    }
    assert delete_issue_label(client, "l1") == {"success": True, "id": "l1"}


def test_retire_issue_label() -> None:
    """Retire is the soft-delete — preserves history, hides from autocomplete."""
    client = MagicMock()
    client.call.return_value = {
        "issueLabelRetire": {
            "success": True,
            "issueLabel": {"id": "l1", "name": "old", "retiredAt": "2026-05-09T13:00:00Z"},
        }
    }
    result = retire_issue_label(client, "l1")
    assert result["retiredAt"] == "2026-05-09T13:00:00Z"
    query = client.call.call_args[0][0]
    assert "issueLabelRetire" in query
