"""Template tools — wraps Linear's templateCreate / templateUpdate / templateDelete."""
from __future__ import annotations

from typing import Any

from linear_extras.linear_client import LinearClient

_CREATE_MUTATION = """
mutation TemplateCreate($input: TemplateCreateInput!) {
  templateCreate(input: $input) {
    success
    template { id name type description color icon }
  }
}
"""

_UPDATE_MUTATION = """
mutation TemplateUpdate($id: String!, $input: TemplateUpdateInput!) {
  templateUpdate(id: $id, input: $input) {
    success
    template { id name type description color icon }
  }
}
"""

_DELETE_MUTATION = """
mutation TemplateDelete($id: String!) {
  templateDelete(id: $id) {
    success
    entity { id }
  }
}
"""


def save_template(
    client: LinearClient,
    *,
    name: str | None = None,
    type: str | None = None,
    template_data: dict | None = None,
    id: str | None = None,
    description: str | None = None,
    color: str | None = None,
    icon: str | None = None,
    team_id: str | None = None,
) -> dict:
    """Create or update a template.

    Create requires: name, type, template_data. Update requires: id.

    type: 'issue' | 'project' | 'document' | 'releaseNote'.
    template_data: JSON dict matching the target entity's fields (e.g. for an issue
                   template, keys like {"title": "...", "description": "..."}).
    """
    fields: dict[str, Any] = {}
    for k, v in (
        ("name", name),
        ("description", description),
        ("color", color),
        ("icon", icon),
        ("teamId", team_id),
        ("templateData", template_data),
    ):
        if v is not None:
            fields[k] = v

    if id is None:
        # Create — name, type, templateData all required by the API.
        if not name or not type or template_data is None:
            raise ValueError("save_template create requires name, type, and template_data")
        fields["type"] = type
        data = client.call(_CREATE_MUTATION, {"input": fields})
        payload = data.get("templateCreate") or {}
    else:
        if type is not None:
            # Update API doesn't accept type changes — fail loudly rather than silently drop.
            raise ValueError("templateUpdate doesn't accept type changes; recreate instead")
        data = client.call(_UPDATE_MUTATION, {"id": id, "input": fields})
        payload = data.get("templateUpdate") or {}

    if not payload.get("success"):
        raise RuntimeError(f"template save returned success=false: {data!r}")
    return payload.get("template") or {}


def delete_template(client: LinearClient, id: str) -> dict:
    """Delete a template by ID."""
    data = client.call(_DELETE_MUTATION, {"id": id})
    payload = data.get("templateDelete") or {}
    return {"success": bool(payload.get("success")), "id": (payload.get("entity") or {}).get("id")}
