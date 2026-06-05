"""Tests for template tools — mocked transport."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from linear_extras.tools.templates import delete_template, save_template


def test_save_template_create_requires_three_fields() -> None:
    client = MagicMock()
    with pytest.raises(ValueError) as exc:
        save_template(client, name="just-a-name")
    assert "type" in str(exc.value) or "template_data" in str(exc.value)


def test_save_template_create_passes_input_fields() -> None:
    client = MagicMock()
    client.call.return_value = {
        "templateCreate": {"success": True, "template": {"id": "t1", "name": "bug"}}
    }
    result = save_template(
        client,
        name="bug",
        type="issue",
        template_data={"title": "Bug: ", "priority": 1},
        description="d",
        color="#fff",
    )
    assert result == {"id": "t1", "name": "bug"}
    variables = client.call.call_args[0][1]
    assert variables["input"]["name"] == "bug"
    assert variables["input"]["type"] == "issue"
    assert variables["input"]["templateData"] == {"title": "Bug: ", "priority": 1}
    assert variables["input"]["description"] == "d"
    assert variables["input"]["color"] == "#fff"


def test_save_template_update_dispatches_to_update_mutation() -> None:
    client = MagicMock()
    client.call.return_value = {
        "templateUpdate": {"success": True, "template": {"id": "t1", "name": "renamed"}}
    }
    save_template(client, id="t1", name="renamed")
    query = client.call.call_args[0][0]
    assert "templateUpdate" in query
    variables = client.call.call_args[0][1]
    assert variables["id"] == "t1"


def test_save_template_update_rejects_type_change() -> None:
    """Linear's templateUpdate doesn't accept type changes — fail loudly rather than silently drop."""
    client = MagicMock()
    with pytest.raises(ValueError) as exc:
        save_template(client, id="t1", type="document")
    assert "type" in str(exc.value)


def test_delete_template() -> None:
    client = MagicMock()
    client.call.return_value = {
        "templateDelete": {"success": True, "entity": {"id": "t1"}}
    }
    assert delete_template(client, "t1") == {"success": True, "id": "t1"}
