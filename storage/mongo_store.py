"""MongoDB persistence for the complete application state."""

from copy import deepcopy

from pymongo import MongoClient, ReplaceOne


COLLECTION_KEYS = {
    "farmers": "farmer_id",
    "lands": "land_id",
    "crops": "crop_code",
    "cultivations": "record_id",
    "weather_soil": "observation_id",
    "market_prices": "price_id",
    "users": "user_id",
    "client_activity": "activity_id",
    "dispatch_orders": "order_id",
}


class MongoStore:
    """Persist app records in dedicated collections with a bootstrap marker."""

    def __init__(self, uri: str, database: str) -> None:
        self.client = MongoClient(
            uri,
            appname="KisanKinetic",
            serverSelectionTimeoutMS=10000,
            connectTimeoutMS=10000,
            retryWrites=True,
        )
        self.client.admin.command("ping")
        self.database = self.client[database]
        self.database["users"].create_index("email", unique=True)
        self.database["users"].create_index("username", unique=True)
        self._persisted_state: dict[str, dict[str, dict]] | None = None
        self._initialized = False

    def load_state(self) -> dict | None:
        """Load all collections after the first complete import has committed."""
        if not self.database["metadata"].find_one({"_id": "initialized"}):
            return None
        self._initialized = True
        state = {}
        persisted_state = {}
        for collection_name, key_field in COLLECTION_KEYS.items():
            records = []
            persisted_records = {}
            for document in self.database[collection_name].find({}):
                document.pop("_id", None)
                records.append(document)
                record_id = document.get(key_field)
                if record_id:
                    persisted_records[str(record_id)] = deepcopy(document)
            state[collection_name] = records
            persisted_state[collection_name] = persisted_records
        self._persisted_state = persisted_state
        return state

    def save_state(self, state: dict) -> None:
        """Persist only changed records and collections in one transaction."""
        previous_state = self._persisted_state or {}
        current_state = {}
        changes = {}
        for collection_name, key_field in COLLECTION_KEYS.items():
            records = state.get(collection_name, [])
            current_records = {}
            for record in records:
                record_id = record.get(key_field)
                if not record_id:
                    raise ValueError(
                        f"Missing {key_field} for a MongoDB {collection_name} record."
                    )
                current_records[str(record_id)] = deepcopy(record)

            previous_records = previous_state.get(collection_name, {})
            operations = []
            for record_id, record in current_records.items():
                if previous_records.get(record_id) != record:
                    document = {**record, "_id": record_id}
                    operations.append(
                        ReplaceOne({"_id": record_id}, document, upsert=True)
                    )
            removed_ids = set(previous_records) - set(current_records)
            if operations or removed_ids:
                changes[collection_name] = (operations, list(removed_ids))
            current_state[collection_name] = current_records

        if not changes and self._initialized:
            return

        with self.client.start_session() as session:
            with session.start_transaction():
                for collection_name, (operations, removed_ids) in changes.items():
                    collection = self.database[collection_name]
                    if operations:
                        collection.bulk_write(operations, ordered=False, session=session)
                    if removed_ids:
                        collection.delete_many(
                            {"_id": {"$in": removed_ids}}, session=session
                        )
                if not self._initialized:
                    self.database["metadata"].replace_one(
                        {"_id": "initialized"},
                        {"_id": "initialized", "schema_version": 1},
                        upsert=True,
                        session=session,
                    )

        self._persisted_state = current_state
        self._initialized = True
