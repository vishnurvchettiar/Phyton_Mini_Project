"""Integration tests for auth segregation, CRUD APIs, and export downloads."""

import shutil

import app as app_module
import config
from storage import AgriDataManager


def test_public_vs_authenticated_dashboards():
    # 1. Unauthenticated visitor sees public site & login, not dashboards
    anon = app_module.app.test_client()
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
    assert anon.post("/api/inventory/process-dispatch").status_code == 401
    assert anon.post("/api/inventory/undo").status_code == 401
    assert anon.post("/api/admin/activity/ACT-1001/approve").status_code == 401

    # 2. Client login gets Client Dashboard and is blocked from Admin
    client = app_module.app.test_client()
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
    assert client.post("/api/inventory/process-dispatch").status_code == 403
    assert client.post("/api/inventory/undo").status_code == 403
    assert client.post("/api/admin/activity/ACT-1001/approve").status_code == 403
    client_boot = client.get("/api/bootstrap").get_json()
    assert "users" not in client_boot
    assert "client_activity" not in client_boot
    assert "admin123" not in client.get("/login").get_data(as_text=True)

    for fmt in ("csv", "json", "txt", "bin", "pickle"):
        assert client.get(f"/download/{fmt}").status_code == 200

    # 3. Admin login gets Admin Dashboard with full client & system visibility
    admin = app_module.app.test_client()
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


def test_end_to_end_client_and_admin_mutations(tmp_path, monkeypatch):
    """Test client registration, CRUD submissions, dispatch booking, and admin approval."""
    data_tmp = tmp_path / "data"
    shutil.copytree(config.DATA_DIR, data_tmp)
    monkeypatch.setattr(config, "DATA_DIR", data_tmp)
    monkeypatch.setattr(
        config,
        "CSV_FILES",
        {k: data_tmp / p.name for k, p in config.CSV_FILES.items()},
    )
    monkeypatch.setattr(config, "JSON_DATA_FILE", data_tmp / "agri_records.json")
    monkeypatch.setattr(config, "TEXT_SUMMARY_FILE", data_tmp / "agri_summary.txt")
    monkeypatch.setattr(config, "PICKLE_DATA_FILE", data_tmp / "agri_records.pkl")
    monkeypatch.setattr(config, "STRUCT_MARKET_FILE", data_tmp / "market_records.bin")
    monkeypatch.setattr(
        config, "CLIENT_ACTIVITY_FILE", data_tmp / "client_activity.json"
    )
    monkeypatch.setattr(
        config, "DISPATCH_ORDERS_FILE", data_tmp / "dispatch_orders.json"
    )
    monkeypatch.setattr(config, "USERS_FILE", data_tmp / "users.json")

    original_dm = app_module.data_manager
    app_module.data_manager = AgriDataManager()
    try:
        client = app_module.app.test_client()
        reg = client.post(
            "/api/auth/register",
            json={
                "name": "Test Farmer",
                "email": "test.farmer@agri.in",
                "password": "password123",
            },
        )
        assert reg.status_code == 200
        assert reg.get_json()["user"]["role"] == "client"

        assert (
            client.post(
                "/api/farmers",
                json={
                    "farmer_id": "FRM-1099",
                    "name": "Meena Devi",
                    "phone": "+919876543210",
                    "email": "meena@agri.in",
                    "village": "Niphad",
                    "district": "Nashik",
                    "state": "Maharashtra",
                },
            ).status_code
            == 200
        )

        assert (
            client.post(
                "/api/lands",
                json={
                    "land_id": "LND-2199",
                    "farmer_id": "FRM-1001",
                    "area_hectares": "1.4",
                    "soil_type": "Black Cotton",
                    "irrigation_type": "Drip",
                    "location": "Niphad East",
                },
            ).status_code
            == 403
        )
        private_boot = client.get("/api/bootstrap").get_json()
        assert [farmer["farmer_id"] for farmer in private_boot["farmers"]] == ["FRM-1099"]
        assert all(record["farmer_id"] == "FRM-1099" for record in private_boot["cultivations"])

        assert (
            client.post(
                "/api/lands",
                json={
                    "land_id": "LND-2099",
                    "farmer_id": "FRM-1099",
                    "area_hectares": "2.4",
                    "soil_type": "Black Cotton",
                    "irrigation_type": "Drip",
                    "location": "Niphad East",
                },
            ).status_code
            == 200
        )

        assert (
            client.post(
                "/api/crops",
                json={
                    "crop_code": "GRNT-109",
                    "crop_name": "Groundnut",
                    "category": "Oilseed",
                    "season": "Kharif",
                    "duration_days": "110",
                    "ideal_temp_c": "27.5",
                },
            ).status_code
            == 200
        )

        assert (
            client.post(
                "/api/cultivations",
                json={
                    "record_id": "CUL-3099",
                    "farmer_id": "FRM-1099",
                    "land_id": "LND-2099",
                    "crop_code": "GRNT-109",
                    "season": "Kharif",
                    "year": "2026",
                    "sowing_date": "2026-06-15",
                    "harvest_date": "2026-10-05",
                    "area_planted_ha": "2.4",
                    "yield_kg": "4800",
                },
            ).status_code
            == 200
        )

        assert (
            client.post(
                "/api/inventory/dispatch",
                json={
                    "order_id": "DSP-901",
                    "crop_code": "GRNT-109",
                    "market_name": "Latur APMC",
                    "quantity_kg": "500",
                    "actor": "Forged Admin Identity",
                },
            ).status_code
            == 200
        )

        pending_activity = next(
            item
            for item in app_module.data_manager.client_activity
            if item.get("metadata", {}).get("order_id") == "DSP-901"
        )
        assert pending_activity["actor"] == "Test Farmer"
        assert app_module.data_manager.dispatch_orders[-1]["owner_id"] == private_boot["user"]["user_id"]
        reloaded_pending = AgriDataManager()
        assert [order.order_id for order in reloaded_pending.inventory.dispatch_queue] == ["DSP-901"]
        overbooked = client.post(
            "/api/inventory/dispatch",
            json={
                "order_id": "DSP-902",
                "crop_code": "GRNT-109",
                "market_name": "Latur APMC",
                "quantity_kg": 4500,
            },
        )
        assert overbooked.status_code == 400
        assert len(app_module.data_manager.dispatch_orders) == 1

        # Client cannot process dispatch or undo stack
        assert client.post("/api/inventory/process-dispatch").status_code == 403
        assert client.post("/api/inventory/undo").status_code == 403
        assert client.post("/api/auth/logout").status_code == 200

        # Admin logs in, sees pending booking, approves it, and processes FIFO queue
        admin = app_module.app.test_client()
        assert (
            admin.post(
                "/api/auth/login",
                json={"identifier": "admin", "password": "admin123"},
            ).status_code
            == 200
        )
        boot = admin.get("/api/bootstrap?charts=1").get_json()
        pending = [
            item for item in boot["client_activity"] if item.get("status") == "Pending"
        ]
        assert pending
        act_id = pending[0]["activity_id"]
        assert admin.post("/api/inventory/process-dispatch").status_code == 409
        assert admin.post(f"/api/admin/activity/{act_id}/approve").status_code == 200
        assert admin.post("/api/inventory/process-dispatch").status_code == 200
        reloaded_shipped = AgriDataManager()
        shipped = next(item for item in reloaded_shipped.dispatch_orders if item["order_id"] == "DSP-901")
        assert shipped["status"] == "Dispatched"
        assert not reloaded_shipped.inventory.dispatch_queue
        assert admin.post("/api/inventory/undo").status_code == 200
    finally:
        app_module.data_manager = original_dm


def test_client_report_charts_visible_after_signin(tmp_path, monkeypatch):
    """Client report chart images must load immediately after sign-in and even if cache is empty."""
    data_tmp = tmp_path / "data"
    shutil.copytree(config.DATA_DIR, data_tmp)
    monkeypatch.setattr(config, "DATA_DIR", data_tmp)
    monkeypatch.setattr(
        config,
        "CSV_FILES",
        {k: data_tmp / p.name for k, p in config.CSV_FILES.items()},
    )
    monkeypatch.setattr(config, "JSON_DATA_FILE", data_tmp / "agri_records.json")
    monkeypatch.setattr(config, "TEXT_SUMMARY_FILE", data_tmp / "agri_summary.txt")
    monkeypatch.setattr(config, "PICKLE_DATA_FILE", data_tmp / "agri_records.pkl")
    monkeypatch.setattr(config, "STRUCT_MARKET_FILE", data_tmp / "market_records.bin")
    monkeypatch.setattr(config, "CLIENT_ACTIVITY_FILE", data_tmp / "client_activity.json")
    monkeypatch.setattr(config, "DISPATCH_ORDERS_FILE", data_tmp / "dispatch_orders.json")
    monkeypatch.setattr(config, "USERS_FILE", data_tmp / "users.json")

    charts_tmp = tmp_path / "private_charts"
    charts_tmp.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(config, "CHARTS_DIR", charts_tmp)

    original_dm = app_module.data_manager
    app_module.data_manager = AgriDataManager()
    try:
        client = app_module.app.test_client()
        login_resp = client.post(
            "/api/auth/login",
            json={"identifier": "arjun.deshmukh@agri.in", "password": "farmer123"},
        )
        assert login_resp.status_code == 200
        charts = login_resp.get_json()["state"]["reports"]["charts"]
        for key in ("crop_chart", "season_chart", "market_chart"):
            with client.get(f"/api/reports/charts/{charts[key]}") as img_resp:
                assert img_resp.status_code == 200, f"Chart {key} failed right after client login"
                assert img_resp.mimetype == "image/png"
                assert img_resp.data.startswith(b"\x89PNG\r\n\x1a\n")

        # Even if generated chart files are removed on disk, requesting them regenerates on demand
        shutil.rmtree(charts_tmp)
        charts_tmp.mkdir(parents=True, exist_ok=True)
        for key in ("crop_chart", "season_chart", "market_chart"):
            with client.get(f"/api/reports/charts/{charts[key]}") as img_resp:
                assert img_resp.status_code == 200, f"Chart {key} failed on-demand regeneration"
                assert img_resp.mimetype == "image/png"
                assert img_resp.data.startswith(b"\x89PNG\r\n\x1a\n")
    finally:
        app_module.data_manager = original_dm
