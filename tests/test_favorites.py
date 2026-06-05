"""Tests for favorite tools — mocked transport."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from linear_extras.tools.favorites import delete_favorite, save_favorite


def test_save_favorite_create_maps_target_type_to_field() -> None:
    """target_type='issue' should map to issueId in the input dict."""
    client = MagicMock()
    client.call.return_value = {
        "favoriteCreate": {"success": True, "favorite": {"id": "f1", "type": "issue"}}
    }
    result = save_favorite(client, target_type="issue", target_id="issue-uuid")
    assert result == {"id": "f1", "type": "issue"}
    variables = client.call.call_args[0][1]
    assert variables["input"] == {"issueId": "issue-uuid"}


def test_save_favorite_create_handles_each_supported_target_type() -> None:
    client = MagicMock()
    client.call.return_value = {
        "favoriteCreate": {"success": True, "favorite": {"id": "f1"}}
    }
    cases = [
        ("project", "projectId"),
        ("customView", "customViewId"),
        ("document", "documentId"),
        ("label", "labelId"),
        ("initiative", "initiativeId"),
    ]
    for target_type, expected_field in cases:
        save_favorite(client, target_type=target_type, target_id="x")
        variables = client.call.call_args[0][1]
        assert expected_field in variables["input"], (
            f"target_type={target_type} should map to {expected_field}"
        )


def test_save_favorite_create_rejects_unknown_target_type() -> None:
    client = MagicMock()
    with pytest.raises(ValueError) as exc:
        save_favorite(client, target_type="nonsense", target_id="x")
    assert "nonsense" in str(exc.value)


def test_save_favorite_update_only_passes_mutable_fields() -> None:
    client = MagicMock()
    client.call.return_value = {
        "favoriteUpdate": {"success": True, "favorite": {"id": "f1"}}
    }
    save_favorite(client, id="f1", folder_name="Pinned", sort_order=1.5)
    query = client.call.call_args[0][0]
    assert "favoriteUpdate" in query
    variables = client.call.call_args[0][1]
    assert variables["id"] == "f1"
    assert variables["input"] == {"folderName": "Pinned", "sortOrder": 1.5}


def test_delete_favorite() -> None:
    client = MagicMock()
    client.call.return_value = {
        "favoriteDelete": {"success": True, "entity": {"id": "f1"}}
    }
    assert delete_favorite(client, "f1") == {"success": True, "id": "f1"}
