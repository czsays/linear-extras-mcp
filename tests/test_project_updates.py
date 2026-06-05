"""Tests for project_updates tools — mocked LinearClient, no live API calls."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from linear_extras.tools.project_updates import (
    delete_project_update,
    save_project_update,
)


def test_save_project_update_resolves_uuid_directly() -> None:
    """A 36-char UUID-shaped string skips the name lookup."""
    client = MagicMock()
    client.call.return_value = {
        "projectUpdateCreate": {
            "success": True,
            "projectUpdate": {"id": "u1", "body": "hi", "health": "onTrack"},
        }
    }
    project_uuid = "00000000-0000-0000-0000-000000000000"
    result = save_project_update(client, project_uuid, body="hi", health="onTrack")
    # Single call (the create) — no name-lookup roundtrip.
    assert client.call.call_count == 1
    args = client.call.call_args
    variables = args[0][1]
    assert variables["input"]["projectId"] == project_uuid
    assert result == {"id": "u1", "body": "hi", "health": "onTrack"}


def test_save_project_update_resolves_by_name() -> None:
    """A non-UUID string triggers a project-by-name lookup, then create."""
    client = MagicMock()
    client.call.side_effect = [
        # First call: name → id lookup
        {"projects": {"nodes": [{"id": "uuid-of-pilot", "name": "my-project"}]}},
        # Second call: create with the resolved id
        {
            "projectUpdateCreate": {
                "success": True,
                "projectUpdate": {"id": "u1", "body": "hi"},
            }
        },
    ]
    save_project_update(client, "my-project", body="hi")
    assert client.call.call_count == 2
    create_vars = client.call.call_args_list[1][0][1]
    assert create_vars["input"]["projectId"] == "uuid-of-pilot"


def test_save_project_update_raises_on_unknown_project() -> None:
    """Unknown project name must raise loudly, not silently send the wrong ID."""
    client = MagicMock()
    client.call.return_value = {"projects": {"nodes": []}}
    with pytest.raises(ValueError) as exc:
        save_project_update(client, "no-such-project", body="hi")
    assert "no-such-project" in str(exc.value)


def test_save_project_update_raises_on_success_false() -> None:
    """If Linear returns success=false, we surface that instead of pretending it worked."""
    client = MagicMock()
    project_uuid = "00000000-0000-0000-0000-000000000000"
    client.call.return_value = {
        "projectUpdateCreate": {"success": False, "projectUpdate": None}
    }
    with pytest.raises(RuntimeError) as exc:
        save_project_update(client, project_uuid, body="hi")
    assert "success=false" in str(exc.value)


def test_delete_project_update() -> None:
    client = MagicMock()
    client.call.return_value = {
        "projectUpdateDelete": {"success": True, "entity": {"id": "u1"}}
    }
    result = delete_project_update(client, "u1")
    assert result == {"success": True, "id": "u1"}
    args = client.call.call_args
    variables = args[0][1]
    assert variables == {"id": "u1"}
