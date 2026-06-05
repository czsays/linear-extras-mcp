"""Custom view tools — wraps Linear's customViewCreate / customViewUpdate / customViewDelete."""
from __future__ import annotations

from typing import Any

from linear_extras.linear_client import LinearClient

_CREATE_MUTATION = """
mutation CustomViewCreate($input: CustomViewCreateInput!) {
  customViewCreate(input: $input) {
    success
    customView { id name description shared icon color }
  }
}
"""

_UPDATE_MUTATION = """
mutation CustomViewUpdate($id: String!, $input: CustomViewUpdateInput!) {
  customViewUpdate(id: $id, input: $input) {
    success
    customView { id name description shared icon color }
  }
}
"""

_DELETE_MUTATION = """
mutation CustomViewDelete($id: String!) {
  customViewDelete(id: $id) {
    success
    entity { id }
  }
}
"""


def save_custom_view(
    client: LinearClient,
    *,
    name: str | None = None,
    id: str | None = None,
    description: str | None = None,
    icon: str | None = None,
    color: str | None = None,
    shared: bool | None = None,
    filter_data: dict | None = None,
    team_id: str | None = None,
    project_id: str | None = None,
    owner_id: str | None = None,
) -> dict:
    """Create or update a custom view.

    Create requires: name. Update requires: id.

    filter_data: an IssueFilter dict (Linear's standard filter shape, e.g. {"state": {"name": {"eq": "..."}}}).
    """
    fields: dict[str, Any] = {}
    for k, v in (
        ("name", name),
        ("description", description),
        ("icon", icon),
        ("color", color),
        ("shared", shared),
        ("filterData", filter_data),
        ("teamId", team_id),
        ("projectId", project_id),
        ("ownerId", owner_id),
    ):
        if v is not None:
            fields[k] = v

    if id is None:
        if not name:
            raise ValueError("save_custom_view create requires name")
        data = client.call(_CREATE_MUTATION, {"input": fields})
        payload = data.get("customViewCreate") or {}
    else:
        data = client.call(_UPDATE_MUTATION, {"id": id, "input": fields})
        payload = data.get("customViewUpdate") or {}

    if not payload.get("success"):
        raise RuntimeError(f"custom view save returned success=false: {data!r}")
    return payload.get("customView") or {}


def delete_custom_view(client: LinearClient, id: str) -> dict:
    """Delete a custom view by ID."""
    data = client.call(_DELETE_MUTATION, {"id": id})
    payload = data.get("customViewDelete") or {}
    return {"success": bool(payload.get("success")), "id": (payload.get("entity") or {}).get("id")}
