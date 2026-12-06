"""MongoDB persistence for the complete application state."""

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

    def load_state(self) -> dict | None:
        """Load all collections after the first complete import has committed."""
        if not self.database["metadata"].find_one({"_id": "initialized"}):
            return None
        state = {}
        for collection_name, key_field in COLLECTION_KEYS.items():
            records = []
            for document in self.database[collection_name].find({}):
                document.pop("_id", None)
                records.append(document)
            state[collection_name] = records
        return state

    def save_state(self, state: dict) -> None:
        """Replace each collection from the manager snapshot in one transaction."""
        with self.client.start_session() as session:
            with session.start_transaction():
                for collection_name, key_field in COLLECTION_KEYS.items():
                    collection = self.database[collection_name]
                    records = state.get(collection_name, [])
                    operations = []
                    ids = []
                    for record in records:
                        record_id = record.get(key_field)
                        if not record_id:
                            raise ValueError(
                                f"Missing {key_field} for a MongoDB {collection_name} record."
                            )
                        document = {**record, "_id": str(record_id)}
                        operations.append(
                            ReplaceOne({"_id": str(record_id)}, document, upsert=True)
                        )
                        ids.append(str(record_id))
                    if operations:
                        collection.bulk_write(operations, ordered=False, session=session)
                    collection.delete_many(
                        {"_id": {"$nin": ids}} if ids else {}, session=session
                    )
                self.database["metadata"].replace_one(
                    {"_id": "initialized"},
                    {"_id": "initialized", "schema_version": 1},
                    upsert=True,
                    session=session,
                )
