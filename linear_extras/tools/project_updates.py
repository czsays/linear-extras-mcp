"""Project update tools — wraps Linear's projectUpdateCreate / projectUpdateDelete."""
from __future__ import annotations

from typing import Literal

from linear_extras.linear_client import LinearClient

ProjectHealth = Literal["onTrack", "atRisk", "offTrack"]

_CREATE_MUTATION = """
mutation ProjectUpdateCreate($input: ProjectUpdateCreateInput!) {
  projectUpdateCreate(input: $input) {
    success
    projectUpdate {
      id
      body
      health
      url
      createdAt
      project { id name }
    }
  }
}
"""

_DELETE_MUTATION = """
mutation ProjectUpdateDelete($id: String!) {
  projectUpdateDelete(id: $id) {
    success
    entity { id }
  }
}
"""


def _resolve_project_id(client: LinearClient, project: str) -> str:
    """Accept a project ID, slug, or name. Returns the UUID."""
    # If it already looks like a UUID, return as-is.
    if len(project) == 36 and project.count("-") == 4:
        return project
    # Otherwise look up by name.
    query = """
    query ProjectByName($name: String!) {
      projects(filter: { name: { eq: $name } }, first: 1) {
        nodes { id name }
      }
    }
    """
    data = client.call(query, {"name": project})
    nodes = (data.get("projects") or {}).get("nodes") or []
    if not nodes:
        raise ValueError(f"No project found with name {project!r}")
    return nodes[0]["id"]


def save_project_update(
    client: LinearClient,
    project: str,
    body: str,
    health: ProjectHealth = "onTrack",
) -> dict:
    """Create a project update.

    Args:
        project: Project UUID, slug, or exact name.
        body: Markdown body of the update.
        health: One of onTrack / atRisk / offTrack.
    """
    project_id = _resolve_project_id(client, project)
    data = client.call(
        _CREATE_MUTATION,
        {"input": {"projectId": project_id, "body": body, "health": health}},
    )
    payload = data.get("projectUpdateCreate") or {}
    if not payload.get("success"):
        raise RuntimeError(f"projectUpdateCreate returned success=false: {data!r}")
    return payload.get("projectUpdate") or {}


def delete_project_update(client: LinearClient, id: str) -> dict:
    """Delete a project update by ID."""
    data = client.call(_DELETE_MUTATION, {"id": id})
    payload = data.get("projectUpdateDelete") or {}
    return {"success": bool(payload.get("success")), "id": (payload.get("entity") or {}).get("id")}
