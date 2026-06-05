"""Favorite tools — wraps Linear's favoriteCreate / favoriteUpdate / favoriteDelete."""
from __future__ import annotations

from linear_extras.linear_client import LinearClient

# Map a friendly target_type name to the FavoriteCreateInput field that holds the target ID.
_TARGET_TYPE_FIELD = {
    "issue": "issueId",
    "project": "projectId",
    "customView": "customViewId",
    "document": "documentId",
    "cycle": "cycleId",
    "label": "labelId",
    "user": "userId",
    "initiative": "initiativeId",
    "customer": "customerId",
    "dashboard": "dashboardId",
    "roadmap": "roadmapId",
}

_CREATE_MUTATION = """
mutation FavoriteCreate($input: FavoriteCreateInput!) {
  favoriteCreate(input: $input) {
    success
    favorite { id type folderName }
  }
}
"""

_UPDATE_MUTATION = """
mutation FavoriteUpdate($id: String!, $input: FavoriteUpdateInput!) {
  favoriteUpdate(id: $id, input: $input) {
    success
    favorite { id type folderName }
  }
}
"""

_DELETE_MUTATION = """
mutation FavoriteDelete($id: String!) {
  favoriteDelete(id: $id) {
    success
    entity { id }
  }
}
"""


def save_favorite(
    client: LinearClient,
    *,
    target_type: str | None = None,
    target_id: str | None = None,
    id: str | None = None,
    folder_name: str | None = None,
    parent_id: str | None = None,
    sort_order: float | None = None,
) -> dict:
    """Create or update a favorite.

    Create: pass target_type + target_id (e.g. target_type="issue", target_id=<uuid>).
    Update: pass id; only folder_name / parent_id / sort_order are mutable on update.
    """
    if id is None:
        # Create
        if target_type is None or target_id is None:
            raise ValueError("save_favorite create requires target_type and target_id")
        if target_type not in _TARGET_TYPE_FIELD:
            raise ValueError(
                f"unknown target_type {target_type!r}; expected one of {sorted(_TARGET_TYPE_FIELD)}"
            )
        input_data: dict = {_TARGET_TYPE_FIELD[target_type]: target_id}
        if folder_name is not None:
            input_data["folderName"] = folder_name
        if parent_id is not None:
            input_data["parentId"] = parent_id
        if sort_order is not None:
            input_data["sortOrder"] = sort_order
        data = client.call(_CREATE_MUTATION, {"input": input_data})
        payload = data.get("favoriteCreate") or {}
    else:
        update_data: dict = {}
        if folder_name is not None:
            update_data["folderName"] = folder_name
        if parent_id is not None:
            update_data["parentId"] = parent_id
        if sort_order is not None:
            update_data["sortOrder"] = sort_order
        data = client.call(_UPDATE_MUTATION, {"id": id, "input": update_data})
        payload = data.get("favoriteUpdate") or {}

    if not payload.get("success"):
        raise RuntimeError(f"favorite save returned success=false: {data!r}")
    return payload.get("favorite") or {}


def delete_favorite(client: LinearClient, id: str) -> dict:
    """Delete a favorite by ID."""
    data = client.call(_DELETE_MUTATION, {"id": id})
    payload = data.get("favoriteDelete") or {}
    return {"success": bool(payload.get("success")), "id": (payload.get("entity") or {}).get("id")}
