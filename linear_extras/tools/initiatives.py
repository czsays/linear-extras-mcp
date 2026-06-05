"""Initiative tools — wraps Linear's initiativeCreate / initiativeUpdate / initiativeArchive /
initiativeDelete and the initiativeToProject relationship mutations.

The official MCP exposes initiative *references* in other tools' inputs (save_project addInitiatives,
save_document initiative) but no Initiative CRUD or membership management.
"""
from __future__ import annotations

from typing import Any

from linear_extras.linear_client import LinearClient

_INITIATIVE_FIELDS = (
    "id name slugId description status color icon targetDate sortOrder "
    "createdAt updatedAt archivedAt url "
    "owner { id name }"
)
# Note: Initiative `labels` field requires the "Initiative labels" workspace feature
# (Linear plan-tier gated). Querying it on a workspace without the feature raises
# "Feature 'Initiative labels' is not enabled" and rolls back the mutation. Keep the
# default selection lean; callers that need initiative labels can extend.

_CREATE_MUTATION = f"""
mutation InitiativeCreate($input: InitiativeCreateInput!) {{
  initiativeCreate(input: $input) {{
    success
    initiative {{ {_INITIATIVE_FIELDS} }}
  }}
}}
"""

_UPDATE_MUTATION = f"""
mutation InitiativeUpdate($id: String!, $input: InitiativeUpdateInput!) {{
  initiativeUpdate(id: $id, input: $input) {{
    success
    initiative {{ {_INITIATIVE_FIELDS} }}
  }}
}}
"""

_ARCHIVE_MUTATION = """
mutation InitiativeArchive($id: String!) {
  initiativeArchive(id: $id) { success }
}
"""

_DELETE_MUTATION = """
mutation InitiativeDelete($id: String!) {
  initiativeDelete(id: $id) { success }
}
"""

_GET_QUERY = f"""
query Initiative($id: String!) {{
  initiative(id: $id) {{
    {_INITIATIVE_FIELDS}
    projects {{ nodes {{ id name slugId url }} }}
  }}
}}
"""

_LIST_QUERY = f"""
query Initiatives($filter: InitiativeFilter, $first: Int, $after: String, $includeArchived: Boolean) {{
  initiatives(filter: $filter, first: $first, after: $after, includeArchived: $includeArchived) {{
    nodes {{ {_INITIATIVE_FIELDS} }}
    pageInfo {{ hasNextPage endCursor }}
  }}
}}
"""

_LINK_PROJECT_MUTATION = """
mutation InitiativeToProjectCreate($input: InitiativeToProjectCreateInput!) {
  initiativeToProjectCreate(input: $input) {
    success
    initiativeToProject {
      id sortOrder
      initiative { id name }
      project { id name slugId }
    }
  }
}
"""

_UNLINK_PROJECT_MUTATION = """
mutation InitiativeToProjectDelete($id: String!) {
  initiativeToProjectDelete(id: $id) { success }
}
"""

_FIND_LINK_QUERY = """
query InitiativeProjectLinks($id: String!) {
  initiative(id: $id) {
    id
    projects { nodes { id } }
  }
  initiativeToProjects(first: 250) {
    nodes {
      id
      initiative { id }
      project { id }
    }
  }
}
"""


def save_initiative(
    client: LinearClient,
    *,
    name: str | None = None,
    id: str | None = None,
    description: str | None = None,
    owner_id: str | None = None,
    color: str | None = None,
    icon: str | None = None,
    status: str | None = None,
    target_date: str | None = None,
    content: str | None = None,
    sort_order: float | None = None,
    label_ids: list[str] | None = None,
) -> dict:
    """Create or update an initiative.

    Create requires: name. Update requires: id.

    status: 'Planned' | 'Active' | 'Completed' (Linear's InitiativeStatus enum, capitalized).
    target_date: ISO date string YYYY-MM-DD.
    label_ids: issue-namespace label IDs to tag the initiative with.
    """
    fields: dict[str, Any] = {}
    for k, v in (
        ("name", name),
        ("description", description),
        ("ownerId", owner_id),
        ("color", color),
        ("icon", icon),
        ("status", status),
        ("targetDate", target_date),
        ("content", content),
        ("sortOrder", sort_order),
        ("labelIds", label_ids),
    ):
        if v is not None:
            fields[k] = v

    if id is None:
        if "name" not in fields:
            raise ValueError("save_initiative create requires `name`")
        data = client.call(_CREATE_MUTATION, {"input": fields})
        payload = data.get("initiativeCreate") or {}
    else:
        if not fields:
            raise ValueError("save_initiative update requires at least one field to change")
        data = client.call(_UPDATE_MUTATION, {"id": id, "input": fields})
        payload = data.get("initiativeUpdate") or {}

    if not payload.get("success"):
        raise RuntimeError(f"initiative save returned success=false: {data!r}")
    return payload.get("initiative") or {}


def get_initiative(client: LinearClient, id: str) -> dict:
    """Fetch an initiative by ID, including its member projects."""
    data = client.call(_GET_QUERY, {"id": id})
    initiative = data.get("initiative")
    if not initiative:
        raise RuntimeError(f"initiative not found: {id}")
    return initiative


def list_initiatives(
    client: LinearClient,
    *,
    name_contains: str | None = None,
    status: str | None = None,
    include_archived: bool = False,
    first: int = 50,
    after: str | None = None,
) -> dict:
    """List initiatives with optional filters.

    Returns {nodes: [...], hasNextPage: bool, endCursor: str}.
    """
    filter_input: dict[str, Any] = {}
    if name_contains is not None:
        filter_input["name"] = {"contains": name_contains}
    if status is not None:
        filter_input["status"] = {"eq": status}

    variables: dict[str, Any] = {"first": first, "includeArchived": include_archived}
    if filter_input:
        variables["filter"] = filter_input
    if after is not None:
        variables["after"] = after

    data = client.call(_LIST_QUERY, variables)
    page = data.get("initiatives") or {}
    return {
        "nodes": page.get("nodes") or [],
        "hasNextPage": bool((page.get("pageInfo") or {}).get("hasNextPage")),
        "endCursor": (page.get("pageInfo") or {}).get("endCursor"),
    }


def archive_initiative(client: LinearClient, id: str) -> dict:
    """Archive an initiative (soft-delete, preserves history). Prefer this over delete."""
    data = client.call(_ARCHIVE_MUTATION, {"id": id})
    return {"success": bool((data.get("initiativeArchive") or {}).get("success"))}


def delete_initiative(client: LinearClient, id: str) -> dict:
    """Hard-delete an initiative. Cascades to projects' membership; prefer archive."""
    data = client.call(_DELETE_MUTATION, {"id": id})
    return {"success": bool((data.get("initiativeDelete") or {}).get("success"))}


def add_project_to_initiative(
    client: LinearClient,
    *,
    initiative_id: str,
    project_id: str,
    sort_order: float | None = None,
) -> dict:
    """Attach a project to an initiative. Returns the InitiativeToProject relationship."""
    fields: dict[str, Any] = {"initiativeId": initiative_id, "projectId": project_id}
    if sort_order is not None:
        fields["sortOrder"] = sort_order
    data = client.call(_LINK_PROJECT_MUTATION, {"input": fields})
    payload = data.get("initiativeToProjectCreate") or {}
    if not payload.get("success"):
        raise RuntimeError(f"initiativeToProjectCreate returned success=false: {data!r}")
    return payload.get("initiativeToProject") or {}


def remove_project_from_initiative(
    client: LinearClient,
    *,
    initiative_id: str,
    project_id: str,
) -> dict:
    """Detach a project from an initiative.

    Linear's `initiativeToProjectDelete` takes the relationship ID, not (initiative_id, project_id),
    so this helper does the lookup first.
    """
    data = client.call(_FIND_LINK_QUERY, {"id": initiative_id})
    links = (data.get("initiativeToProjects") or {}).get("nodes") or []
    target_id = next(
        (
            link["id"]
            for link in links
            if (link.get("initiative") or {}).get("id") == initiative_id
            and (link.get("project") or {}).get("id") == project_id
        ),
        None,
    )
    if target_id is None:
        raise RuntimeError(
            f"no initiativeToProject link found for initiative={initiative_id} project={project_id}"
        )
    result = client.call(_UNLINK_PROJECT_MUTATION, {"id": target_id})
    return {
        "success": bool((result.get("initiativeToProjectDelete") or {}).get("success")),
        "linkId": target_id,
    }
