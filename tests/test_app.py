"""Integration tests for Flask routes and export downloads (Member 5)."""

from app import app


def test_flask_routes_and_downloads():
    client = app.test_client()
    for route in (
        "/",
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

    for fmt in ("csv", "json", "txt", "bin", "pickle"):
        dl = client.get(f"/download/{fmt}")
        assert dl.status_code == 200
