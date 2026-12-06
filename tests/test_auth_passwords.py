"""Password hash migration and password reset security tests."""

import json
import threading

from argon2 import PasswordHasher
from werkzeug.security import generate_password_hash

import app as app_module
import config
from storage import AgriDataManager


def _manager_with_user(tmp_path, monkeypatch):
    users_file = tmp_path / "users.json"
    monkeypatch.setattr(config, "USERS_FILE", users_file)
    manager = AgriDataManager.__new__(AgriDataManager)
    manager._lock = threading.RLock()
    manager.users = [
        {
            "user_id": "USR-9001",
            "name": "Demo User",
            "email": "demo@example.test",
            "username": "demo",
            "role": "client",
            "farmer_id": "",
            "password_hash": generate_password_hash("LegacyDemoPass!23", method="scrypt"),
            "created_at": "2026-12-01T00:00:00+00:00",
            "last_login": None,
        }
    ]
    manager._save_users()
    return manager, users_file


def test_legacy_scrypt_login_migrates_to_argon2id(tmp_path, monkeypatch):
    manager, _ = _manager_with_user(tmp_path, monkeypatch)
    legacy_hash = manager.users[0]["password_hash"]
    assert legacy_hash.startswith("scrypt:")

    assert manager.authenticate_user("demo", "incorrect-password") is None
    assert manager.users[0]["password_hash"] == legacy_hash

    public_user = manager.authenticate_user("demo@example.test", "LegacyDemoPass!23")
    migrated_hash = manager.users[0]["password_hash"]
    assert public_user["username"] == "demo"
    assert "password_hash" not in public_user
    assert migrated_hash.startswith("$argon2id$")
    assert PasswordHasher().verify(migrated_hash, "LegacyDemoPass!23")


def test_password_reset_is_generic_one_time_and_stores_only_token_digest(
    tmp_path, monkeypatch, caplog
):
    manager, users_file = _manager_with_user(tmp_path, monkeypatch)
    monkeypatch.setattr(app_module, "data_manager", manager)
    delivered = {}

    def capture_reset_email(email, token):
        delivered.update(email=email, token=token)
        return True

    monkeypatch.setattr(app_module, "_send_password_reset_email", capture_reset_email)
    client = app_module.app.test_client()
    with client.session_transaction() as session:
        session["user"] = manager._public_user(manager.users[0])
        session["auth_version"] = manager.auth_version("USR-9001")

    known = client.post(
        "/api/auth/request-password-reset", json={"email": "demo@example.test"}
    )
    unknown = client.post(
        "/api/auth/request-password-reset", json={"email": "absent@example.test"}
    )
    assert known.status_code == unknown.status_code == 200
    assert known.get_json()["message"] == unknown.get_json()["message"]
    token = delivered["token"]
    persisted = json.loads(users_file.read_text(encoding="utf-8"))[0]
    assert token not in users_file.read_text(encoding="utf-8")
    assert persisted["password_reset_token_hash"] != token

    reset = client.post(
        "/api/auth/reset-password",
        json={"token": token, "password": "NewDemoPassword!456"},
    )
    assert reset.status_code == 200
    assert client.get("/api/auth/me").get_json()["user"] is None
    assert client.post(
        "/api/auth/reset-password",
        json={"token": token, "password": "AnotherDemoPass!789"},
    ).status_code == 400
    assert manager.authenticate_user("demo", "LegacyDemoPass!23") is None
    assert manager.authenticate_user("demo", "NewDemoPassword!456") is not None
    assert manager.users[0]["password_hash"].startswith("$argon2id$")
    assert "LegacyDemoPass!23" not in caplog.text
    assert "NewDemoPassword!456" not in caplog.text
