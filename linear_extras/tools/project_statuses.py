"""Project status tools — wraps Linear's projectStatusCreate / projectStatusUpdate / projectStatusArchive."""
from __future__ import annotations

from typing import Any, Literal

from linear_extras.linear_client import LinearClient

ProjectStatusType = Literal["backlog", "planned", "started", "paused", "completed", "canceled"]

_CREATE_MUTATION = """
mutation ProjectStatusCreate($input: ProjectStatusCreateInput!) {
  projectStatusCreate(input: $input) {
    success
    projectStatus { id name type color position description indefinite }
  }
}
"""

_UPDATE_MUTATION = """
mutation ProjectStatusUpdate($id: String!, $input: ProjectStatusUpdateInput!) {
  projectStatusUpdate(id: $id, input: $input) {
    success
    projectStatus { id name type color position description indefinite }
  }
}
"""

_ARCHIVE_MUTATION = """
mutation ProjectStatusArchive($id: String!) {
  projectStatusArchive(id: $id) {
    success
  }
}
"""


def save_project_status(
    client: LinearClient,
    *,
    name: str | None = None,
    type: str | None = None,
    color: str | None = None,
    position: float | None = None,
    id: str | None = None,
    description: str | None = None,
    indefinite: bool | None = None,
) -> dict:
    """Create or update a project status.

    Create requires: name, type, color, position. Update requires: id.

    type: 'backlog' | 'planned' | 'started' | 'paused' | 'completed' | 'canceled'.
    color: HEX string, e.g. '#bec2c8'.
    position: float, controls ordering in the workspace's project flow.
    """
    fields: dict[str, Any] = {}
    for k, v in (
        ("name", name),
        ("type", type),
        ("color", color),
        ("position", position),
        ("description", description),
        ("indefinite", indefinite),
    ):
        if v is not None:
            fields[k] = v

    if id is None:
        # All four are required by the API for create.
        missing = [k for k in ("name", "type", "color", "position") if k not in fields]
        if missing:
            raise ValueError(f"save_project_status create requires {missing}")
        data = client.call(_CREATE_MUTATION, {"input": fields})
        payload = data.get("projectStatusCreate") or {}
    else:
        data = client.call(_UPDATE_MUTATION, {"id": id, "input": fields})
        payload = data.get("projectStatusUpdate") or {}

    if not payload.get("success"):
        raise RuntimeError(f"project status save returned success=false: {data!r}")
    return payload.get("projectStatus") or {}


def archive_project_status(client: LinearClient, id: str) -> dict:
    """Archive a project status by ID."""
    data = client.call(_ARCHIVE_MUTATION, {"id": id})
    payload = data.get("projectStatusArchive") or {}
    return {"success": bool(payload.get("success"))}
