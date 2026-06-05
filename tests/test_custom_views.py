"""Tests for custom view tools — mocked transport."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from linear_extras.tools.custom_views import delete_custom_view, save_custom_view


def test_save_custom_view_create_requires_name() -> None:
    client = MagicMock()
    with pytest.raises(ValueError):
        save_custom_view(client)


def test_save_custom_view_create_passes_filter_data() -> None:
    client = MagicMock()
    client.call.return_value = {
        "customViewCreate": {
            "success": True,
            "customView": {"id": "v1", "name": "Stuck sessions"},
        }
    }
    filt = {"state": {"name": {"eq": "Awaiting CZ"}}}
    save_custom_view(
        client,
        name="Stuck sessions",
        description="Issues blocked on me",
        filter_data=filt,
        shared=True,
    )
    variables = client.call.call_args[0][1]
    assert variables["input"]["name"] == "Stuck sessions"
    assert variables["input"]["filterData"] == filt
    assert variables["input"]["shared"] is True


def test_save_custom_view_update_dispatches_correctly() -> None:
    client = MagicMock()
    client.call.return_value = {
        "customViewUpdate": {"success": True, "customView": {"id": "v1"}}
    }
    save_custom_view(client, id="v1", description="updated desc")
    query = client.call.call_args[0][0]
    assert "customViewUpdate" in query


def test_delete_custom_view() -> None:
    client = MagicMock()
    client.call.return_value = {
        "customViewDelete": {"success": True, "entity": {"id": "v1"}}
    }
    assert delete_custom_view(client, "v1") == {"success": True, "id": "v1"}
