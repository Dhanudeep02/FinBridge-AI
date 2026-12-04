"""Role-to-permission mapping for organization RBAC."""

from collections.abc import Mapping
from typing import Any

ORG_ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "owner": frozenset(
        {
            "org:read",
            "org:update",
            "members:read",
            "members:invite",
            "members:update",
            "members:remove",
            "operations:manage",
            "operations:record",
        }
    ),
    "manager": frozenset(
        {
            "org:read",
            "members:read",
            "operations:manage",
            "operations:record",
        }
    ),
    "staff": frozenset(
        {
            "org:read",
            "operations:record",
        }
    ),
}


def get_effective_permissions(
    role: str,
    overrides: Mapping[str, Any] | None = None,
) -> list[str]:
    """Resolve effective sorted permission list for an organization membership."""
    perms = set(ORG_ROLE_PERMISSIONS.get(role, frozenset()))
    if overrides:
        for perm, allowed in overrides.items():
            if allowed is True:
                perms.add(perm)
            elif allowed is False:
                perms.discard(perm)
    return sorted(perms)


def has_org_permission(
    role: str,
    permission: str,
    overrides: Mapping[str, Any] | None = None,
) -> bool:
    """Return True if the membership holds the requested permission."""
    return permission in get_effective_permissions(role, overrides)

