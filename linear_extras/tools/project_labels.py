"""Project label tools — wraps Linear's projectLabelCreate / Update / Delete / Retire / Restore
plus a thin wrapper over projectUpdate that just sets `labelIds`.

Project labels are a *separate* namespace from issue labels in Linear. The official MCP only exposes
`list_project_labels`; create / update / delete / apply are all gaps that this module fills.
"""
from __future__ import annotations

from typing import Any

from linear_extras.linear_client import LinearClient

_LABEL_FIELDS = (
    "id name description color isGroup createdAt updatedAt "
    "parent { id name } "
    "creator { id name }"
)

_CREATE_MUTATION = f"""
mutation ProjectLabelCreate($input: ProjectLabelCreateInput!) {{
  projectLabelCreate(input: $input) {{
    success
    projectLabel {{ {_LABEL_FIELDS} }}
  }}
}}
"""

_UPDATE_MUTATION = f"""
mutation ProjectLabelUpdate($id: String!, $input: ProjectLabelUpdateInput!) {{
  projectLabelUpdate(id: $id, input: $input) {{
    success
    projectLabel {{ {_LABEL_FIELDS} }}
  }}
}}
"""

_DELETE_MUTATION = """
mutation ProjectLabelDelete($id: String!) {
  projectLabelDelete(id: $id) { success entityId }
}
"""

_RETIRE_MUTATION = f"""
mutation ProjectLabelRetire($id: String!) {{
  projectLabelRetire(id: $id) {{
    success
    projectLabel {{ {_LABEL_FIELDS} retiredAt: updatedAt }}
  }}
}}
"""

_RESTORE_MUTATION = f"""
mutation ProjectLabelRestore($id: String!) {{
  projectLabelRestore(id: $id) {{
    success
    projectLabel {{ {_LABEL_FIELDS} }}
  }}
}}
"""

_LIST_QUERY = f"""
query ProjectLabels($filter: ProjectLabelFilter, $first: Int, $after: String, $includeArchived: Boolean) {{
  projectLabels(filter: $filter, first: $first, after: $after, includeArchived: $includeArchived) {{
    nodes {{ {_LABEL_FIELDS} }}
    pageInfo {{ hasNextPage endCursor }}
  }}
}}
"""

_GET_QUERY = f"""
query ProjectLabel($id: String!) {{
  projectLabel(id: $id) {{ {_LABEL_FIELDS} }}
}}
"""

_PROJECT_GET_LABEL_IDS_QUERY = """
query ProjectLabelIds($id: String!) {
  project(id: $id) {
    id
    labels { nodes { id name } }
  }
}
"""

_APPLY_LABELS_MUTATION = """
mutation ProjectApplyLabels($id: String!, $labelIds: [String!]!) {
  projectUpdate(id: $id, input: { labelIds: $labelIds }) {
    success
    project {
      id name
      labels { nodes { id name } }
    }
  }
}
"""


def save_project_label(
    client: LinearClient,
    *,
    name: str | None = None,
    id: str | None = None,
    description: str | None = None,
    color: str | None = None,
    parent_id: str | None = None,
    is_group: bool | None = None,
) -> dict:
    """Create or update a project label.

    Create requires: name. Update requires: id.
    parent_id: ID of a parent label (project labels support nesting like issue labels).
    is_group: when true, this label can have children but cannot be applied to projects directly.
    """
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

    if id is None:
        if "name" not in fields:
            raise ValueError("save_project_label create requires `name`")
        data = client.call(_CREATE_MUTATION, {"input": fields})
        payload = data.get("projectLabelCreate") or {}
    else:
        if not fields:
            raise ValueError("save_project_label update requires at least one field to change")
        data = client.call(_UPDATE_MUTATION, {"id": id, "input": fields})
        payload = data.get("projectLabelUpdate") or {}

    if not payload.get("success"):
        raise RuntimeError(f"project label save returned success=false: {data!r}")
    return payload.get("projectLabel") or {}


def get_project_label(client: LinearClient, id: str) -> dict:
    data = client.call(_GET_QUERY, {"id": id})
    label = data.get("projectLabel")
    if not label:
        raise RuntimeError(f"project label not found: {id}")
    return label


def list_project_labels(
    client: LinearClient,
    *,
    name_contains: str | None = None,
    parent_id: str | None = None,
    include_archived: bool = False,
    first: int = 100,
    after: str | None = None,
) -> dict:
    """List project labels with optional filters.

    Returns {nodes: [...], hasNextPage: bool, endCursor: str}.
    """
    filter_input: dict[str, Any] = {}
    if name_contains is not None:
        filter_input["name"] = {"contains": name_contains}
    if parent_id is not None:
        filter_input["parent"] = {"id": {"eq": parent_id}}

    variables: dict[str, Any] = {"first": first, "includeArchived": include_archived}
    if filter_input:
        variables["filter"] = filter_input
    if after is not None:
        variables["after"] = after

    data = client.call(_LIST_QUERY, variables)
    page = data.get("projectLabels") or {}
    return {
        "nodes": page.get("nodes") or [],
        "hasNextPage": bool((page.get("pageInfo") or {}).get("hasNextPage")),
        "endCursor": (page.get("pageInfo") or {}).get("endCursor"),
    }


def delete_project_label(client: LinearClient, id: str) -> dict:
    """Hard-delete a project label. Prefer retire_project_label for most cases."""
    data = client.call(_DELETE_MUTATION, {"id": id})
    payload = data.get("projectLabelDelete") or {}
    return {"success": bool(payload.get("success")), "id": payload.get("entityId")}


def retire_project_label(client: LinearClient, id: str) -> dict:
    """Retire (soft-delete) a project label. Hides from autocomplete, preserves history.
    Symmetric with retire_issue_label.
    """
    data = client.call(_RETIRE_MUTATION, {"id": id})
    payload = data.get("projectLabelRetire") or {}
    if not payload.get("success"):
        raise RuntimeError(f"projectLabelRetire returned success=false: {data!r}")
    return payload.get("projectLabel") or {}


def restore_project_label(client: LinearClient, id: str) -> dict:
    """Restore a previously retired project label."""
    data = client.call(_RESTORE_MUTATION, {"id": id})
    payload = data.get("projectLabelRestore") or {}
    if not payload.get("success"):
        raise RuntimeError(f"projectLabelRestore returned success=false: {data!r}")
    return payload.get("projectLabel") or {}


def apply_project_labels(
    client: LinearClient,
    *,
    project_id: str,
    label_ids: list[str],
    mode: str = "replace",
) -> dict:
    """Apply a set of project labels to a project.

    mode='replace' (default): the label set becomes exactly `label_ids`.
    mode='add': labels are merged with whatever is already applied (union).
    mode='remove': any of `label_ids` already on the project are removed; others left alone.

    Wraps projectUpdate(id, input:{labelIds:[...]}). The official MCP's save_project labels
    field doesn't persist; use this until that's fixed upstream.
    """
    if mode not in ("replace", "add", "remove"):
        raise ValueError(f"mode must be replace / add / remove, got {mode!r}")

    if mode == "replace":
        target_ids = list(label_ids)
    else:
        existing = client.call(_PROJECT_GET_LABEL_IDS_QUERY, {"id": project_id})
        current_nodes = (
            ((existing.get("project") or {}).get("labels") or {}).get("nodes") or []
        )
        current_ids = [n["id"] for n in current_nodes]
        if mode == "add":
            target_ids = list(dict.fromkeys(current_ids + list(label_ids)))
        else:  # remove
            removeset = set(label_ids)
            target_ids = [lid for lid in current_ids if lid not in removeset]

    data = client.call(
        _APPLY_LABELS_MUTATION,
        {"id": project_id, "labelIds": target_ids},
    )
    payload = data.get("projectUpdate") or {}
    if not payload.get("success"):
        raise RuntimeError(f"projectUpdate(labelIds) returned success=false: {data!r}")
    return payload.get("project") or {}
