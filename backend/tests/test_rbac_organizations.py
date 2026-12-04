"""Organization isolation, role-based access control, invitations, and admin tests."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.users.models import User


def _auth_headers(client: TestClient, email: str, name: str = "Test User") -> tuple[dict[str, str], str]:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "Password123",
            "preferred_language": "en",
        },
    )
    assert res.status_code == 201
    body = res.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]["id"]


def test_organization_creation_and_cross_org_isolation(client: TestClient) -> None:
    owner_headers, _ = _auth_headers(client, "owner1@example.com", "Owner One")
    outsider_headers, _ = _auth_headers(client, "outsider@example.com", "Outsider")

    create_res = client.post(
        "/api/v1/organizations",
        json={"name": "Kirana Mart", "business_type": "retail", "currency": "INR"},
        headers=owner_headers,
    )
    assert create_res.status_code == 201
    org = create_res.json()
    org_id = org["id"]
    assert org["caller_role"] == "owner"
    assert "members:invite" in org["caller_permissions"]

    # Outsider cannot list or access Owner One's organization.
    assert client.get("/api/v1/organizations", headers=outsider_headers).json() == []
    assert client.get(f"/api/v1/organizations/{org_id}", headers=outsider_headers).status_code == 403
    assert (
        client.get(f"/api/v1/organizations/{org_id}/members", headers=outsider_headers).status_code
        == 403
    )
    assert (
        client.get(f"/api/v1/organizations/{org_id}/staff-workspace", headers=outsider_headers).status_code
        == 403
    )


def test_staff_and_manager_invitation_and_rbac_boundaries(client: TestClient) -> None:
    owner_headers, _ = _auth_headers(client, "bizowner@example.com", "Biz Owner")
    staff_headers, _ = _auth_headers(client, "staff1@example.com", "Staff One")
    manager_headers, _ = _auth_headers(client, "mgr1@example.com", "Manager One")
    other_headers, _ = _auth_headers(client, "other@example.com", "Other User")

    org_id = client.post(
        "/api/v1/organizations",
        json={"name": "Tech Repairs", "business_type": "services"},
        headers=owner_headers,
    ).json()["id"]

    # Owner invites staff1 as staff and mgr1 as manager.
    inv_staff = client.post(
        f"/api/v1/organizations/{org_id}/invitations",
        json={"email": "staff1@example.com", "role": "staff"},
        headers=owner_headers,
    )
    assert inv_staff.status_code == 201
    staff_token = inv_staff.json()["invite_token"]

    inv_mgr = client.post(
        f"/api/v1/organizations/{org_id}/invitations",
        json={"email": "mgr1@example.com", "role": "manager"},
        headers=owner_headers,
    )
    assert inv_mgr.status_code == 201
    mgr_token = inv_mgr.json()["invite_token"]

    # Another user cannot accept staff1's invitation even with the token.
    stolen = client.post(
        "/api/v1/organizations/invitations/accept",
        json={"invite_token": staff_token},
        headers=other_headers,
    )
    assert stolen.status_code == 403

    # Staff sees pending invitation and accepts it.
    mine = client.get("/api/v1/organizations/invitations/mine", headers=staff_headers)
    assert mine.status_code == 200
    assert len(mine.json()) == 1

    accepted_staff = client.post(
        "/api/v1/organizations/invitations/accept",
        json={"invite_token": staff_token},
        headers=staff_headers,
    )
    assert accepted_staff.status_code == 200
    assert accepted_staff.json()["caller_role"] == "staff"

    accepted_mgr = client.post(
        "/api/v1/organizations/invitations/accept",
        json={"invite_token": mgr_token},
        headers=manager_headers,
    )
    assert accepted_mgr.status_code == 200
    assert accepted_mgr.json()["caller_role"] == "manager"

    # Staff can read org and access staff-workspace, but is denied management-summary, members, and updates.
    assert client.get(f"/api/v1/organizations/{org_id}", headers=staff_headers).status_code == 200
    assert (
        client.get(f"/api/v1/organizations/{org_id}/staff-workspace", headers=staff_headers).status_code
        == 200
    )
    assert (
        client.get(f"/api/v1/organizations/{org_id}/management-summary", headers=staff_headers).status_code
        == 403
    )
    assert client.get(f"/api/v1/organizations/{org_id}/members", headers=staff_headers).status_code == 403
    assert (
        client.put(
            f"/api/v1/organizations/{org_id}",
            json={"name": "Hacked Name", "business_type": "services"},
            headers=staff_headers,
        ).status_code
        == 403
    )

    # Manager can view members and management-summary, but cannot invite or update org profile.
    members_res = client.get(f"/api/v1/organizations/{org_id}/members", headers=manager_headers)
    assert members_res.status_code == 200
    assert len(members_res.json()) == 3
    assert (
        client.get(f"/api/v1/organizations/{org_id}/management-summary", headers=manager_headers).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/invitations",
            json={"email": "new@example.com", "role": "staff"},
            headers=manager_headers,
        ).status_code
        == 403
    )

    # Owner promotes staff to manager, then removes them.
    staff_member_id = next(m["id"] for m in members_res.json() if m["email"] == "staff1@example.com")
    promote = client.put(
        f"/api/v1/organizations/{org_id}/members/{staff_member_id}",
        json={"role": "manager"},
        headers=owner_headers,
    )
    assert promote.status_code == 200
    assert promote.json()["role"] == "manager"

    remove = client.delete(
        f"/api/v1/organizations/{org_id}/members/{staff_member_id}",
        headers=owner_headers,
    )
    assert remove.status_code == 204
    assert (
        client.get(f"/api/v1/organizations/{org_id}/staff-workspace", headers=staff_headers).status_code
        == 403
    )


def test_admin_permissions_and_user_deactivation(client: TestClient, db_session: Session) -> None:
    user_headers, user_id = _auth_headers(client, "regular@example.com", "Regular User")
    admin_headers, admin_id = _auth_headers(client, "admin@example.com", "Admin User")

    # Regular user cannot call admin APIs.
    assert client.get("/api/v1/admin/users", headers=user_headers).status_code == 403
    assert client.get("/api/v1/admin/audit-logs", headers=user_headers).status_code == 403

    # Promote admin@example.com in DB (never self-assignable via API).
    admin_user = db_session.query(User).filter(User.email == "admin@example.com").one()
    admin_user.platform_role = "admin"
    db_session.commit()

    # Admin can list users and audit logs.
    users_list = client.get("/api/v1/admin/users", headers=admin_headers)
    assert users_list.status_code == 200
    assert len(users_list.json()) == 2
    assert client.get("/api/v1/admin/audit-logs", headers=admin_headers).status_code == 200

    # Admin can safely assign an existing user to an organization.
    owner_headers, _ = _auth_headers(client, "orgowner@example.com", "Org Owner")
    org_id = client.post(
        "/api/v1/organizations",
        json={"name": "Admin Assisted Shop", "business_type": "retail"},
        headers=owner_headers,
    ).json()["id"]

    assign = client.post(
        f"/api/v1/admin/organizations/{org_id}/members",
        json={"user_email": "regular@example.com", "role": "staff"},
        headers=admin_headers,
    )
    assert assign.status_code == 200
    assert assign.json()["role"] == "staff"

    # Admin cannot deactivate themselves; can deactivate regular user.
    assert (
        client.patch(
            f"/api/v1/admin/users/{admin_id}/status",
            json={"is_active": False},
            headers=admin_headers,
        ).status_code
        == 400
    )

    deactivate = client.patch(
        f"/api/v1/admin/users/{user_id}/status",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert deactivate.status_code == 200
    assert deactivate.json()["is_active"] is False

    # Deactivated user cannot access protected endpoints or log in.
    assert client.get("/api/v1/auth/me", headers=user_headers).status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "regular@example.com", "password": "Password123"},
        ).status_code
        == 403
    )

