"""Issue label management — wraps Linear's issueLabelUpdate / issueLabelDelete / issueLabelRetire.

Note: the official MCP exposes `create_issue_label` already, so this module only fills the
delete / update / retire gaps. Retire is the soft-delete: the label disappears from autocomplete
but historical references remain intact (use this 99% of the time instead of delete).
"""
from __future__ import annotations

from typing import Any

from linear_extras.linear_client import LinearClient

_UPDATE_MUTATION = """
mutation IssueLabelUpdate($id: String!, $input: IssueLabelUpdateInput!) {
  issueLabelUpdate(id: $id, input: $input) {
    success
    issueLabel { id name color description parent { id name } }
  }
}
"""

_DELETE_MUTATION = """
mutation IssueLabelDelete($id: String!) {
  issueLabelDelete(id: $id) {
    success
    entity { id }
  }
}
"""

_RETIRE_MUTATION = """
mutation IssueLabelRetire($id: String!) {
  issueLabelRetire(id: $id) {
    success
    issueLabel { id name retiredAt }
  }
}
"""


def update_issue_label(
    client: LinearClient,
    id: str,
    *,
    name: str | None = None,
    description: str | None = None,
    color: str | None = None,
    parent_id: str | None = None,
    is_group: bool | None = None,
) -> dict:
    """Update an issue label by ID. All fields optional; pass only what you want to change."""
    fields: dict[str, Any] = {}
    for k, v in (
        ("name", name),
        ("description", description),
        ("color", color),
        ("parentId", parent_id),
        ("isGroup", is_group),
    ):
        if v is not None:
            fields[k] = v

    if not fields:
        raise ValueError("update_issue_label requires at least one field to change")

    data = client.call(_UPDATE_MUTATION, {"id": id, "input": fields})
    payload = data.get("issueLabelUpdate") or {}
    if not payload.get("success"):
        raise RuntimeError(f"issueLabelUpdate returned success=false: {data!r}")
    return payload.get("issueLabel") or {}


def delete_issue_label(client: LinearClient, id: str) -> dict:
    """Hard-delete an issue label. Prefer retire_issue_label for most use cases —
    delete cascades and removes the label from historical issues.
    """
    data = client.call(_DELETE_MUTATION, {"id": id})
    payload = data.get("issueLabelDelete") or {}
    return {"success": bool(payload.get("success")), "id": (payload.get("entity") or {}).get("id")}


def retire_issue_label(client: LinearClient, id: str) -> dict:
    """Retire an issue label (soft-delete). Hides from autocomplete, preserves history.
    To restore a retired label, set `retiredAt: null` via update_issue_label.
    """
    data = client.call(_RETIRE_MUTATION, {"id": id})
    payload = data.get("issueLabelRetire") or {}
    if not payload.get("success"):
        raise RuntimeError(f"issueLabelRetire returned success=false: {data!r}")
    return payload.get("issueLabel") or {}
