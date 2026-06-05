"""Tests for project label management tools — mocked transport."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from linear_extras.tools.project_labels import (
    apply_project_labels,
    delete_project_label,
    get_project_label,
    list_project_labels,
    restore_project_label,
    retire_project_label,
    save_project_label,
)


# --- save_project_label ------------------------------------------------------


def test_save_project_label_create_requires_name() -> None:
    client = MagicMock()
    with pytest.raises(ValueError, match="name"):
        save_project_label(client)


def test_save_project_label_create() -> None:
    client = MagicMock()
    client.call.return_value = {
        "projectLabelCreate": {
            "success": True,
            "projectLabel": {"id": "pl1", "name": "surface/cc"},
        }
    }
    save_project_label(client, name="surface/cc", parent_id="parent-id", color="#fff")
    variables = client.call.call_args[0][1]
    assert variables["input"] == {
        "name": "surface/cc",
        "parentId": "parent-id",
        "color": "#fff",
    }


def test_save_project_label_update_requires_field() -> None:
    client = MagicMock()
    with pytest.raises(ValueError, match="at least one field"):
        save_project_label(client, id="pl1")


def test_save_project_label_update() -> None:
    client = MagicMock()
    client.call.return_value = {
        "projectLabelUpdate": {
            "success": True,
            "projectLabel": {"id": "pl1", "name": "renamed"},
        }
    }
    save_project_label(client, id="pl1", name="renamed")
    variables = client.call.call_args[0][1]
    assert variables == {"id": "pl1", "input": {"name": "renamed"}}


# --- get / list / retire / restore / delete ----------------------------------


def test_get_project_label() -> None:
    client = MagicMock()
    client.call.return_value = {"projectLabel": {"id": "pl1", "name": "x"}}
    assert get_project_label(client, "pl1")["name"] == "x"


def test_get_project_label_missing() -> None:
    client = MagicMock()
    client.call.return_value = {"projectLabel": None}
    with pytest.raises(RuntimeError, match="not found"):
        get_project_label(client, "pl-missing")


def test_list_project_labels_no_filter() -> None:
    client = MagicMock()
    client.call.return_value = {
        "projectLabels": {"nodes": [], "pageInfo": {"hasNextPage": False, "endCursor": None}}
    }
    list_project_labels(client)
    variables = client.call.call_args[0][1]
    assert "filter" not in variables


def test_list_project_labels_with_filter() -> None:
    client = MagicMock()
    client.call.return_value = {
        "projectLabels": {"nodes": [], "pageInfo": {"hasNextPage": False, "endCursor": None}}
    }
    list_project_labels(client, name_contains="surface", parent_id="surface-parent")
    variables = client.call.call_args[0][1]
    assert variables["filter"] == {
        "name": {"contains": "surface"},
        "parent": {"id": {"eq": "surface-parent"}},
    }


def test_retire_project_label() -> None:
    client = MagicMock()
    client.call.return_value = {
        "projectLabelRetire": {"success": True, "projectLabel": {"id": "pl1"}}
    }
    assert retire_project_label(client, "pl1")["id"] == "pl1"


def test_restore_project_label() -> None:
    client = MagicMock()
    client.call.return_value = {
        "projectLabelRestore": {"success": True, "projectLabel": {"id": "pl1"}}
    }
    assert restore_project_label(client, "pl1")["id"] == "pl1"


def test_delete_project_label() -> None:
    """projectLabelDelete returns DeletePayload with `entityId` (singular), not the
    `entity { id }` shape used by issueLabelDelete. Verify the unwrap matches.
    """
    client = MagicMock()
    client.call.return_value = {
        "projectLabelDelete": {"success": True, "entityId": "pl1"}
    }
    assert delete_project_label(client, "pl1") == {"success": True, "id": "pl1"}


# --- apply_project_labels ----------------------------------------------------


def test_apply_project_labels_invalid_mode() -> None:
    client = MagicMock()
    with pytest.raises(ValueError, match="mode must be"):
        apply_project_labels(client, project_id="p1", label_ids=["a"], mode="bogus")


def test_apply_project_labels_replace_does_not_fetch_existing() -> None:
    client = MagicMock()
    client.call.return_value = {
        "projectUpdate": {
            "success": True,
            "project": {"id": "p1", "labels": {"nodes": []}},
        }
    }
    apply_project_labels(client, project_id="p1", label_ids=["a", "b"])
    # Replace mode is one call (the projectUpdate), not two.
    assert client.call.call_count == 1
    variables = client.call.call_args[0][1]
    assert variables == {"id": "p1", "labelIds": ["a", "b"]}


def test_apply_project_labels_add_unions_with_existing() -> None:
    client = MagicMock()
    client.call.side_effect = [
        {"project": {"id": "p1", "labels": {"nodes": [{"id": "a"}, {"id": "b"}]}}},
        {"projectUpdate": {"success": True, "project": {"id": "p1"}}},
    ]
    apply_project_labels(client, project_id="p1", label_ids=["b", "c"], mode="add")
    update_vars = client.call.call_args_list[1][0][1]
    # Order preserved (a, b first; c appended); 'b' not duplicated.
    assert update_vars == {"id": "p1", "labelIds": ["a", "b", "c"]}


def test_apply_project_labels_remove_subtracts_from_existing() -> None:
    client = MagicMock()
    client.call.side_effect = [
        {"project": {"id": "p1", "labels": {"nodes": [{"id": "a"}, {"id": "b"}, {"id": "c"}]}}},
        {"projectUpdate": {"success": True, "project": {"id": "p1"}}},
    ]
    apply_project_labels(client, project_id="p1", label_ids=["b"], mode="remove")
    update_vars = client.call.call_args_list[1][0][1]
    assert update_vars == {"id": "p1", "labelIds": ["a", "c"]}


def test_apply_project_labels_raises_when_success_false() -> None:
    client = MagicMock()
    client.call.return_value = {"projectUpdate": {"success": False, "project": None}}
    with pytest.raises(RuntimeError, match="success=false"):
        apply_project_labels(client, project_id="p1", label_ids=["a"])
