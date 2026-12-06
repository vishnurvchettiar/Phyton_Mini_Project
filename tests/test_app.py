"""Integration tests for Flask routes and export downloads (Member 5)."""

from app import app


def test_flask_routes_and_downloads():
    client = app.test_client()
    for route in (
        "/",
        "/admin",
        "/farmers",
        "/crops",
        "/weather",
        "/market-prices",
        "/analysis",
        "/reports",
    ):
        resp = client.get(route)
        assert resp.status_code == 200, f"Route {route} failed with {resp.status_code}"

    api_resp = client.get("/api/summary")
    assert api_resp.status_code == 200
    assert api_resp.get_json()["counts"]["farmers"] >= 5

    boot_resp = client.get("/api/bootstrap")
    assert boot_resp.status_code == 200
    boot_data = boot_resp.get_json()
    assert len(boot_data["client_activity"]) >= 4
    assert len(boot_data["farmers"]) >= 5

    for asset in ("/static/react/app.js", "/static/react/app.css"):
        asset_resp = client.get(asset)
        assert asset_resp.status_code == 200

    for fmt in ("csv", "json", "txt", "bin", "pickle"):
        dl = client.get(f"/download/{fmt}")
        assert dl.status_code == 200
