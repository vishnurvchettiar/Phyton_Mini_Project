"""Mongo collection serialization tests using an in-memory fake client."""

from contextlib import contextmanager

import storage.mongo_store as mongo_store_module
from storage.mongo_store import MongoStore


class MemoryCollection:
    def __init__(self):
        self.documents = {}

    def create_index(self, *_args, **_kwargs):
        return None

    def find_one(self, query):
        return self.documents.get(query["_id"])

    def find(self, _query):
        return list(self.documents.values())

    def bulk_write(self, operations, **_kwargs):
        for operation in operations:
            doc = operation._doc
            self.documents[doc["_id"]] = doc

    def delete_many(self, query, **_kwargs):
        allowed = query.get("_id", {}).get("$nin", [])
        for key in list(self.documents):
            if key not in allowed:
                del self.documents[key]

    def replace_one(self, query, replacement, upsert=False, **_kwargs):
        if upsert or query["_id"] in self.documents:
            self.documents[query["_id"]] = replacement


class MemoryDatabase:
    def __init__(self):
        self.collections = {}

    def __getitem__(self, name):
        return self.collections.setdefault(name, MemoryCollection())


class MemoryClient:
    def __init__(self, *_args, **_kwargs):
        self.admin = self
        self.database = MemoryDatabase()

    def command(self, _command):
        return {"ok": 1}

    def __getitem__(self, _name):
        return self.database

    @contextmanager
    def start_session(self):
        yield self

    @contextmanager
    def start_transaction(self):
        yield


def test_mongo_store_imports_and_replaces_the_complete_snapshot(monkeypatch):
    client = MemoryClient()
    monkeypatch.setattr(mongo_store_module, "MongoClient", lambda *_a, **_k: client)
    store = MongoStore("mongodb://test", "kisankinetic")

    assert store.load_state() is None
    first_snapshot = {
        "farmers": [{"farmer_id": "FRM-9001", "name": "Test Farmer"}],
        "lands": [],
        "crops": [],
        "cultivations": [],
        "weather_soil": [],
        "market_prices": [],
        "users": [{"user_id": "USR-9001", "email": "test@example.test", "password_hash": "$argon2id$test"}],
        "client_activity": [],
        "dispatch_orders": [],
    }
    store.save_state(first_snapshot)
    assert store.load_state() == first_snapshot

    updated_snapshot = {**first_snapshot, "farmers": []}
    store.save_state(updated_snapshot)
    assert store.load_state() == updated_snapshot
    assert client.database["farmers"].documents == {}
