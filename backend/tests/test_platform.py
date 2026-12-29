def register(client, email="owner@example.test", org="Test Workspace"):
    return client.post("/api/v1/auth/register", json={
        "organization_name": org,
        "full_name": "Test Owner",
        "email": email,
        "password": "Strong-test-password-123",
        "industry": "Technology"
    })

def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["version"] == "1.0.0"

def test_register_and_me(client):
    response = register(client)
    assert response.status_code == 201
    token = response.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "owner@example.test"

def test_tenant_workspace_access(client):
    response = register(client)
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    orgs = client.get("/api/v1/organizations", headers=headers)
    assert orgs.status_code == 200
    org_id = orgs.json()[0]["id"]
    workspace = client.get("/api/v1/workspace", headers={**headers, "X-Organization-ID": org_id})
    assert workspace.status_code == 200
    assert workspace.json()["role"] == "Owner"
    denied = client.get("/api/v1/workspace", headers={**headers, "X-Organization-ID": "not-a-member"})
    assert denied.status_code == 404

def test_login(client):
    register(client)
    response = client.post("/api/v1/auth/login", json={
        "email": "owner@example.test", "password": "Strong-test-password-123"
    })
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"

def test_duplicate_email_rejected(client):
    register(client)
    response = register(client, org="Another Workspace")
    assert response.status_code == 409


def test_member_add_role_change_and_remove_are_tenant_scoped(client):
    owner = register(client, email="owner2@example.test", org="Tenant Alpha")
    owner_token = owner.json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    org_id = client.get("/api/v1/organizations", headers=owner_headers).json()[0]["id"]
    scoped = {**owner_headers, "X-Organization-ID": org_id}

    invited = register(client, email="member2@example.test", org="Tenant Beta")
    added = client.post("/api/v1/workspace/members", headers=scoped, json={"email": "member2@example.test", "role": "Analyst"})
    assert added.status_code == 201
    target_id = added.json()["user_id"]

    changed = client.patch(f"/api/v1/workspace/members/{target_id}/role", headers=scoped, json={"role": "Viewer"})
    assert changed.status_code == 200
    assert changed.json()["role"] == "Viewer"

    members = client.get("/api/v1/workspace/members", headers=scoped).json()["items"]
    assert {m["email"] for m in members} == {"owner2@example.test", "member2@example.test"}

    removed = client.delete(f"/api/v1/workspace/members/{target_id}", headers=scoped)
    assert removed.status_code == 204
    assert len(client.get("/api/v1/workspace/members", headers=scoped).json()["items"]) == 1


def test_owner_cannot_be_demoted_or_removed(client):
    owner = register(client, email="owner3@example.test", org="Tenant Gamma")
    token = owner.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    org_id = client.get("/api/v1/organizations", headers=headers).json()[0]["id"]
    scoped = {**headers, "X-Organization-ID": org_id}
    owner_id = client.get("/api/v1/auth/me", headers=headers).json()["id"]
    demote = client.patch(f"/api/v1/workspace/members/{owner_id}/role", headers=scoped, json={"role": "Viewer"})
    remove = client.delete(f"/api/v1/workspace/members/{owner_id}", headers=scoped)
    assert demote.status_code == 403
    assert remove.status_code == 403

def test_workspace_security_summary_and_audit_pagination(client):
    owner = register(client, email="owner4@example.test", org="Tenant Delta")
    token = owner.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    org_id = client.get("/api/v1/organizations", headers=headers).json()[0]["id"]
    scoped = {**headers, "X-Organization-ID": org_id}
    summary = client.get("/api/v1/workspace/security/summary", headers=scoped)
    assert summary.status_code == 200
    assert summary.json()["active_members"] == 1
    audit = client.get("/api/v1/workspace/audit?limit=1&offset=0", headers=scoped)
    assert audit.status_code == 200
    assert audit.json()["pagination"]["total"] >= 1
