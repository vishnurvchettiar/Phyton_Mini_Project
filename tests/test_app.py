"""Integration tests for auth segregation, Flask routes, and export downloads."""

from app import app


def test_public_vs_authenticated_dashboards():
    # 1. Unauthenticated visitor sees public site & login, not dashboards
    anon = app.test_client()
    for pub_route in ("/", "/login", "/register", "/api/summary"):
        resp = anon.get(pub_route)
        assert resp.status_code == 200, f"Public route {pub_route} failed"

    anon_boot = anon.get("/api/bootstrap").get_json()
    assert anon_boot["user"] is None
    assert "client_activity" not in anon_boot
    assert "users" not in anon_boot

    for protected in ("/dashboard", "/admin", "/farmers", "/crops"):
        resp = anon.get(protected)
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]

    assert anon.post("/api/admin/sync").status_code == 401

    # 2. Client login gets Client Dashboard and is blocked from Admin
    client = app.test_client()
    login_resp = client.post(
        "/api/auth/login",
        json={"identifier": "arjun.deshmukh@agri.in", "password": "farmer123"},
    )
    assert login_resp.status_code == 200
    login_data = login_resp.get_json()
    assert login_data["user"]["role"] == "client"
    assert login_data["redirect_to"] == "/dashboard"

    for route in (
        "/dashboard",
        "/farmers",
        "/crops",
        "/weather",
        "/market-prices",
        "/analysis",
        "/reports",
    ):
        resp = client.get(route)
        assert resp.status_code == 200, f"Client route {route} failed"

    assert client.get("/admin").status_code == 403
    assert client.post("/api/admin/sync").status_code == 403
    client_boot = client.get("/api/bootstrap").get_json()
    assert "users" not in client_boot
    assert "client_activity" not in client_boot

    for fmt in ("csv", "json", "txt", "bin", "pickle"):
        assert client.get(f"/download/{fmt}").status_code == 200

    # 3. Admin login gets Admin Dashboard with full client & system visibility
    admin = app.test_client()
    admin_login = admin.post(
        "/api/auth/login",
        json={"identifier": "admin@kisankinetic.in", "password": "admin123"},
    )
    assert admin_login.status_code == 200
    admin_data = admin_login.get_json()
    assert admin_data["user"]["role"] == "admin"
    assert admin_data["redirect_to"] == "/admin"

    assert admin.get("/admin").status_code == 200
    admin_boot = admin.get("/api/bootstrap").get_json()
    assert len(admin_boot["users"]) >= 3
    assert len(admin_boot["client_activity"]) >= 4
    assert admin.post("/api/admin/sync").status_code == 200

    for asset in ("/static/react/app.js", "/static/react/app.css"):
        assert admin.get(asset).status_code == 200
