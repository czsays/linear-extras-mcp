"""Tests for project status tools — mocked transport."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from linear_extras.tools.project_statuses import (
    archive_project_status,
    save_project_status,
)


def test_save_project_status_create_requires_four_fields() -> None:
    client = MagicMock()
    with pytest.raises(ValueError) as exc:
        save_project_status(client, name="Just a name")
    msg = str(exc.value)
    # All three remaining fields should be in the missing list.
    assert "type" in msg and "color" in msg and "position" in msg


def test_save_project_status_create_succeeds_with_required_fields() -> None:
    client = MagicMock()
    client.call.return_value = {
        "projectStatusCreate": {
            "success": True,
            "projectStatus": {"id": "s1", "name": "Soaking", "type": "started"},
        }
    }
    result = save_project_status(
        client,
        name="Soaking",
        type="started",
        color="#bec2c8",
        position=2.5,
        description="Real-traffic burn-in",
    )
    assert result["id"] == "s1"
    variables = client.call.call_args[0][1]
    assert variables["input"]["type"] == "started"
    assert variables["input"]["position"] == 2.5
    assert variables["input"]["description"] == "Real-traffic burn-in"


def test_save_project_status_update_omits_required_fields() -> None:
    """Update should not require the create-only fields (name, type, color, position)."""
    client = MagicMock()
    client.call.return_value = {
        "projectStatusUpdate": {"success": True, "projectStatus": {"id": "s1"}}
    }
    save_project_status(client, id="s1", description="updated")
    query = client.call.call_args[0][0]
    assert "projectStatusUpdate" in query
    variables = client.call.call_args[0][1]
    assert variables["input"] == {"description": "updated"}


def test_archive_project_status() -> None:
    client = MagicMock()
    client.call.return_value = {"projectStatusArchive": {"success": True}}
    assert archive_project_status(client, "s1") == {"success": True}
    query = client.call.call_args[0][0]
    assert "projectStatusArchive" in query
