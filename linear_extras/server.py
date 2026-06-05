"""linear-extras MCP server — entrypoint.

Run via stdio when spawned by Claude Code (per ~/.claude/settings.json wiring).
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from linear_extras.linear_client import LinearClient
from linear_extras.tools import (
    custom_views,
    favorites,
    initiatives,
    issue_labels,
    project_labels,
    project_statuses,
    project_updates,
    templates,
)

mcp = FastMCP("linear-extras")


# ---------------------------------------------------------------------------
# Project updates (Phase 1)
# ---------------------------------------------------------------------------


@mcp.tool()
def save_project_update(project: str, body: str, health: str = "onTrack") -> dict:
    """Post a project update to a Linear project's Updates feed.

    Args:
        project: Project UUID, slug, or exact name (e.g. 'my-project').
        body: Markdown body of the update.
        health: 'onTrack' | 'atRisk' | 'offTrack' (default 'onTrack').
    """
    if health not in ("onTrack", "atRisk", "offTrack"):
        raise ValueError(f"health must be onTrack / atRisk / offTrack, got {health!r}")
    return project_updates.save_project_update(LinearClient(), project, body, health)  # type: ignore[arg-type]


@mcp.tool()
def delete_project_update(id: str) -> dict:
    """Delete a project update by its ID."""
    return project_updates.delete_project_update(LinearClient(), id)


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------


@mcp.tool()
def save_template(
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
    """
    return templates.save_template(
        LinearClient(),
        name=name,
        type=type,
        template_data=template_data,
        id=id,
        description=description,
        color=color,
        icon=icon,
        team_id=team_id,
    )


@mcp.tool()
def delete_template(id: str) -> dict:
    """Delete a template by ID."""
    return templates.delete_template(LinearClient(), id)


# ---------------------------------------------------------------------------
# Favorites
# ---------------------------------------------------------------------------


@mcp.tool()
def save_favorite(
    target_type: str | None = None,
    target_id: str | None = None,
    id: str | None = None,
    folder_name: str | None = None,
    parent_id: str | None = None,
    sort_order: float | None = None,
) -> dict:
    """Create or update a favorite.

    Create: pass target_type + target_id.
    target_type: 'issue' | 'project' | 'customView' | 'document' | 'cycle' | 'label' |
                 'user' | 'initiative' | 'customer' | 'dashboard' | 'roadmap'.
    Update: pass id; only folder_name / parent_id / sort_order are mutable.
    """
    return favorites.save_favorite(
        LinearClient(),
        target_type=target_type,
        target_id=target_id,
        id=id,
        folder_name=folder_name,
        parent_id=parent_id,
        sort_order=sort_order,
    )


@mcp.tool()
def delete_favorite(id: str) -> dict:
    """Delete a favorite by ID."""
    return favorites.delete_favorite(LinearClient(), id)


# ---------------------------------------------------------------------------
# Custom views
# ---------------------------------------------------------------------------


@mcp.tool()
def save_custom_view(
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
    filter_data: an IssueFilter dict (Linear's standard filter shape).
    """
    return custom_views.save_custom_view(
        LinearClient(),
        name=name,
        id=id,
        description=description,
        icon=icon,
        color=color,
        shared=shared,
        filter_data=filter_data,
        team_id=team_id,
        project_id=project_id,
        owner_id=owner_id,
    )


@mcp.tool()
def delete_custom_view(id: str) -> dict:
    """Delete a custom view by ID."""
    return custom_views.delete_custom_view(LinearClient(), id)


# ---------------------------------------------------------------------------
# Issue labels (delete / update / retire — create is in the official MCP)
# ---------------------------------------------------------------------------


@mcp.tool()
def update_issue_label(
    id: str,
    name: str | None = None,
    description: str | None = None,
    color: str | None = None,
    parent_id: str | None = None,
    is_group: bool | None = None,
) -> dict:
    """Update an issue label. Pass only the fields you want to change."""
    return issue_labels.update_issue_label(
        LinearClient(),
        id,
        name=name,
        description=description,
        color=color,
        parent_id=parent_id,
        is_group=is_group,
    )


@mcp.tool()
def delete_issue_label(id: str) -> dict:
    """Hard-delete an issue label. Prefer retire_issue_label for most cases."""
    return issue_labels.delete_issue_label(LinearClient(), id)


@mcp.tool()
def retire_issue_label(id: str) -> dict:
    """Retire (soft-delete) an issue label. Hides from autocomplete, preserves history."""
    return issue_labels.retire_issue_label(LinearClient(), id)


# ---------------------------------------------------------------------------
# Project statuses
# ---------------------------------------------------------------------------


@mcp.tool()
def save_project_status(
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
    """
    return project_statuses.save_project_status(
        LinearClient(),
        name=name,
        type=type,
        color=color,
        position=position,
        id=id,
        description=description,
        indefinite=indefinite,
    )


@mcp.tool()
def archive_project_status(id: str) -> dict:
    """Archive a project status by ID."""
    return project_statuses.archive_project_status(LinearClient(), id)


# ---------------------------------------------------------------------------
# Initiatives (Phase 3)
# ---------------------------------------------------------------------------


@mcp.tool()
def save_initiative(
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
    """
    return initiatives.save_initiative(
        LinearClient(),
        name=name,
        id=id,
        description=description,
        owner_id=owner_id,
        color=color,
        icon=icon,
        status=status,
        target_date=target_date,
        content=content,
        sort_order=sort_order,
        label_ids=label_ids,
    )


@mcp.tool()
def get_initiative(id: str) -> dict:
    """Fetch an initiative by ID, including its member projects."""
    return initiatives.get_initiative(LinearClient(), id)


@mcp.tool()
def list_initiatives(
    name_contains: str | None = None,
    status: str | None = None,
    include_archived: bool = False,
    first: int = 50,
    after: str | None = None,
) -> dict:
    """List initiatives with optional filters."""
    return initiatives.list_initiatives(
        LinearClient(),
        name_contains=name_contains,
        status=status,
        include_archived=include_archived,
        first=first,
        after=after,
    )


@mcp.tool()
def archive_initiative(id: str) -> dict:
    """Archive an initiative (soft-delete). Prefer over delete."""
    return initiatives.archive_initiative(LinearClient(), id)


@mcp.tool()
def delete_initiative(id: str) -> dict:
    """Hard-delete an initiative. Prefer archive_initiative."""
    return initiatives.delete_initiative(LinearClient(), id)


@mcp.tool()
def add_project_to_initiative(
    initiative_id: str,
    project_id: str,
    sort_order: float | None = None,
) -> dict:
    """Attach a project to an initiative."""
    return initiatives.add_project_to_initiative(
        LinearClient(),
        initiative_id=initiative_id,
        project_id=project_id,
        sort_order=sort_order,
    )


@mcp.tool()
def remove_project_from_initiative(initiative_id: str, project_id: str) -> dict:
    """Detach a project from an initiative."""
    return initiatives.remove_project_from_initiative(
        LinearClient(),
        initiative_id=initiative_id,
        project_id=project_id,
    )


# ---------------------------------------------------------------------------
# Project labels (Phase 3)
# ---------------------------------------------------------------------------


@mcp.tool()
def save_project_label(
    name: str | None = None,
    id: str | None = None,
    description: str | None = None,
    color: str | None = None,
    parent_id: str | None = None,
    is_group: bool | None = None,
) -> dict:
    """Create or update a project label.

    Create requires: name. Update requires: id.
    Project labels are a separate namespace from issue labels.
    """
    return project_labels.save_project_label(
        LinearClient(),
        name=name,
        id=id,
        description=description,
        color=color,
        parent_id=parent_id,
        is_group=is_group,
    )


@mcp.tool()
def get_project_label(id: str) -> dict:
    """Fetch a project label by ID."""
    return project_labels.get_project_label(LinearClient(), id)


@mcp.tool()
def list_project_labels(
    name_contains: str | None = None,
    parent_id: str | None = None,
    include_archived: bool = False,
    first: int = 100,
    after: str | None = None,
) -> dict:
    """List project labels with optional filters."""
    return project_labels.list_project_labels(
        LinearClient(),
        name_contains=name_contains,
        parent_id=parent_id,
        include_archived=include_archived,
        first=first,
        after=after,
    )


@mcp.tool()
def delete_project_label(id: str) -> dict:
    """Hard-delete a project label. Prefer retire_project_label."""
    return project_labels.delete_project_label(LinearClient(), id)


@mcp.tool()
def retire_project_label(id: str) -> dict:
    """Retire (soft-delete) a project label."""
    return project_labels.retire_project_label(LinearClient(), id)


@mcp.tool()
def restore_project_label(id: str) -> dict:
    """Restore a previously retired project label."""
    return project_labels.restore_project_label(LinearClient(), id)


@mcp.tool()
def apply_project_labels(
    project_id: str,
    label_ids: list[str],
    mode: str = "replace",
) -> dict:
    """Apply project labels to a project.

    mode: 'replace' (default — set becomes exactly label_ids) | 'add' (union with existing)
        | 'remove' (subtract from existing).

    Wraps projectUpdate(input:{labelIds:[...]}) — fills the official MCP gap where save_project's
    `labels` field doesn't persist.
    """
    return project_labels.apply_project_labels(
        LinearClient(),
        project_id=project_id,
        label_ids=label_ids,
        mode=mode,
    )


def main() -> None:
    """stdio entrypoint (called via the linear-extras-mcp script)."""
    mcp.run()


if __name__ == "__main__":
    main()
