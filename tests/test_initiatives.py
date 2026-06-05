"""Tests for initiative management tools — mocked transport."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from linear_extras.tools.initiatives import (
    add_project_to_initiative,
    archive_initiative,
    delete_initiative,
    get_initiative,
    list_initiatives,
    remove_project_from_initiative,
    save_initiative,
)


# --- save_initiative ---------------------------------------------------------


def test_save_initiative_create_requires_name() -> None:
    client = MagicMock()
    with pytest.raises(ValueError, match="name"):
        save_initiative(client)


def test_save_initiative_create_passes_only_set_fields() -> None:
    client = MagicMock()
    client.call.return_value = {
        "initiativeCreate": {
            "success": True,
            "initiative": {"id": "i1", "name": "agent-ecosystem"},
        }
    }
    result = save_initiative(client, name="agent-ecosystem", color="#5e6ad2")
    variables = client.call.call_args[0][1]
    assert variables["input"] == {"name": "agent-ecosystem", "color": "#5e6ad2"}
    assert "id" not in variables  # create path passes only `input`
    assert result["id"] == "i1"


def test_save_initiative_update_requires_at_least_one_field() -> None:
    client = MagicMock()
    with pytest.raises(ValueError, match="at least one field"):
        save_initiative(client, id="i1")


def test_save_initiative_update_passes_id_and_input() -> None:
    client = MagicMock()
    client.call.return_value = {
        "initiativeUpdate": {
            "success": True,
            "initiative": {"id": "i1", "description": "new"},
        }
    }
    save_initiative(client, id="i1", description="new")
    variables = client.call.call_args[0][1]
    assert variables == {"id": "i1", "input": {"description": "new"}}


def test_save_initiative_raises_when_success_false() -> None:
    client = MagicMock()
    client.call.return_value = {"initiativeCreate": {"success": False, "initiative": None}}
    with pytest.raises(RuntimeError, match="success=false"):
        save_initiative(client, name="x")


# --- get_initiative ----------------------------------------------------------


def test_get_initiative_returns_data() -> None:
    client = MagicMock()
    client.call.return_value = {
        "initiative": {"id": "i1", "name": "agent-ecosystem", "projects": {"nodes": []}}
    }
    result = get_initiative(client, "i1")
    assert result["name"] == "agent-ecosystem"
    assert result["projects"]["nodes"] == []


def test_get_initiative_missing_raises() -> None:
    client = MagicMock()
    client.call.return_value = {"initiative": None}
    with pytest.raises(RuntimeError, match="not found"):
        get_initiative(client, "missing-id")


# --- list_initiatives --------------------------------------------------------


def test_list_initiatives_no_filter() -> None:
    client = MagicMock()
    client.call.return_value = {
        "initiatives": {
            "nodes": [{"id": "i1", "name": "alpha"}, {"id": "i2", "name": "beta"}],
            "pageInfo": {"hasNextPage": False, "endCursor": None},
        }
    }
    result = list_initiatives(client)
    assert len(result["nodes"]) == 2
    assert result["hasNextPage"] is False
    variables = client.call.call_args[0][1]
    assert "filter" not in variables  # don't send empty filter


def test_list_initiatives_with_filter() -> None:
    client = MagicMock()
    client.call.return_value = {
        "initiatives": {"nodes": [], "pageInfo": {"hasNextPage": False, "endCursor": None}}
    }
    list_initiatives(client, name_contains="agent", status="Active")
    variables = client.call.call_args[0][1]
    assert variables["filter"] == {
        "name": {"contains": "agent"},
        "status": {"eq": "Active"},
    }


# --- archive / delete --------------------------------------------------------


def test_archive_initiative() -> None:
    client = MagicMock()
    client.call.return_value = {"initiativeArchive": {"success": True}}
    assert archive_initiative(client, "i1") == {"success": True}


def test_delete_initiative() -> None:
    client = MagicMock()
    client.call.return_value = {"initiativeDelete": {"success": True}}
    assert delete_initiative(client, "i1") == {"success": True}


# --- add / remove project ----------------------------------------------------


def test_add_project_to_initiative() -> None:
    client = MagicMock()
    client.call.return_value = {
        "initiativeToProjectCreate": {
            "success": True,
            "initiativeToProject": {
                "id": "link1",
                "initiative": {"id": "i1", "name": "agent-ecosystem"},
                "project": {"id": "p1", "name": "agent-memory", "slugId": "abc"},
            },
        }
    }
    result = add_project_to_initiative(client, initiative_id="i1", project_id="p1")
    variables = client.call.call_args[0][1]
    assert variables["input"] == {"initiativeId": "i1", "projectId": "p1"}
    assert result["id"] == "link1"


def test_remove_project_from_initiative_finds_link_then_deletes() -> None:
    """Linear's API takes the relationship ID, not (initiative, project) — verify lookup-then-delete."""
    client = MagicMock()
    # Two calls: one to find the link, one to delete it.
    client.call.side_effect = [
        {
            "initiative": {"id": "i1", "projects": {"nodes": [{"id": "p1"}]}},
            "initiativeToProjects": {
                "nodes": [
                    {"id": "linkA", "initiative": {"id": "i1"}, "project": {"id": "p1"}},
                    {"id": "linkB", "initiative": {"id": "i2"}, "project": {"id": "p1"}},
                ]
            },
        },
        {"initiativeToProjectDelete": {"success": True}},
    ]
    result = remove_project_from_initiative(client, initiative_id="i1", project_id="p1")
    assert result == {"success": True, "linkId": "linkA"}
    # Second call should have used the right link ID.
    delete_vars = client.call.call_args_list[1][0][1]
    assert delete_vars == {"id": "linkA"}


def test_remove_project_from_initiative_raises_when_link_missing() -> None:
    client = MagicMock()
    client.call.return_value = {
        "initiative": {"id": "i1", "projects": {"nodes": []}},
        "initiativeToProjects": {"nodes": []},
    }
    with pytest.raises(RuntimeError, match="no initiativeToProject link"):
        remove_project_from_initiative(client, initiative_id="i1", project_id="p99")
