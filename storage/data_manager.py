"""Unified DataManager coordinating domain models, validation, inventory, and 4-format storage."""

import hashlib
import hmac
import json
import os
import secrets
import threading
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from werkzeug.security import check_password_hash

import config
from models import (
    Crop,
    CropInventoryManager,
    CultivationRecord,
    DispatchOrder,
    Farmer,
    LandParcel,
    MarketPriceRecord,
    WeatherSoilRecord,
)
from storage.binary_store import (
    load_market_struct,
    load_pickle,
    save_market_struct,
    save_pickle,
)
from storage.csv_store import read_csv_records, write_csv_records
from storage.json_store import read_json_records, write_json_records
from storage.mongo_store import MongoStore
from storage.text_store import write_text_summary
from validators import (
    ValidationError,
    validate_crop_payload,
    validate_cultivation_payload,
    validate_farmer_payload,
    validate_land_payload,
    validate_market_payload,
    validate_weather_payload,
)


_PASSWORD_HASHER = PasswordHasher()


def _hash_password(password: str) -> str:
    """Hash new credentials with Argon2id."""
    return _PASSWORD_HASHER.hash(password)


def _verify_password(password_hash: str, password: str) -> bool:
    """Verify Argon2id or a legacy Werkzeug hash without exposing credentials."""
    if password_hash.startswith("$argon2id$"):
        try:
            return _PASSWORD_HASHER.verify(password_hash, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False
    try:
        return check_password_hash(password_hash, password)
    except (ValueError, TypeError):
        return False


def _needs_password_rehash(password_hash: str) -> bool:
    if not password_hash.startswith("$argon2id$"):
        return True
    try:
        return _PASSWORD_HASHER.check_needs_rehash(password_hash)
    except (VerificationError, InvalidHashError):
        return True


class AgriDataManager:
    """Central facade for loading, validating, updating, and persisting all records."""

    def __init__(self) -> None:
        self.farmers: list[Farmer] = []
        self.lands: list[LandParcel] = []
        self.crops: list[Crop] = []
        self.cultivations: list[CultivationRecord] = []
        self.weather_soil: list[WeatherSoilRecord] = []
        self.market_prices: list[MarketPriceRecord] = []
        self.client_activity: list[dict] = []
        self.dispatch_orders: list[dict] = []
        self.users: list[dict] = []
        self.inventory = CropInventoryManager()
        self._lock = threading.RLock()
        if os.getenv("RENDER") == "true" and not config.MONGODB_URI:
            raise RuntimeError("Set MONGODB_URI in Render before deploying persistent data storage.")
        self.mongo_store = None
        if config.MONGODB_URI:
            try:
                self.mongo_store = MongoStore(config.MONGODB_URI, config.MONGODB_DATABASE)
            except Exception:
                raise RuntimeError(
                    "MongoDB connection failed. Check MONGODB_URI, the database user, and Atlas network access."
                ) from None
        self._initializing = True
        self.load_all()
        self._initializing = False
        self._persist_mongo_state()

    def load_all(self) -> None:
        """Load datasets from CSV (falling back to JSON/pickle if CSV is absent) and sync inventory."""
        mongo_state = self.mongo_store.load_state() if self.mongo_store else None
        if mongo_state is not None:
            raw = {key: mongo_state.get(key, []) for key in config.CSV_FILES}
        elif all(path.exists() for path in config.CSV_FILES.values()):
            raw = {
                key: read_csv_records(path) for key, path in config.CSV_FILES.items()
            }
        elif config.JSON_DATA_FILE.exists():
            raw = read_json_records(config.JSON_DATA_FILE)
        elif config.PICKLE_DATA_FILE.exists():
            raw = load_pickle(config.PICKLE_DATA_FILE)
        else:
            raw = {key: [] for key in config.CSV_FILES}

        self.farmers = [Farmer.from_dict(r) for r in raw.get("farmers", [])]
        self.lands = [LandParcel.from_dict(r) for r in raw.get("lands", [])]
        self.crops = [Crop.from_dict(r) for r in raw.get("crops", [])]
        self.cultivations = [
            CultivationRecord.from_dict(r) for r in raw.get("cultivations", [])
        ]
        self.weather_soil = [
            WeatherSoilRecord.from_dict(r) for r in raw.get("weather_soil", [])
        ]
        self.market_prices = [
            MarketPriceRecord.from_dict(r) for r in raw.get("market_prices", [])
        ]
        self.inventory.load_from_records(self.cultivations, self.market_prices)
        self._load_client_activity(
            mongo_state.get("client_activity", []) if mongo_state is not None else None
        )
        self._load_dispatch_orders(
            mongo_state.get("dispatch_orders", []) if mongo_state is not None else None
        )
        self._load_users(mongo_state.get("users", []) if mongo_state is not None else None)

    def _load_users(self, initial_records: list[dict] | None = None) -> None:
        """Load accounts from MongoDB or local storage, then seed when empty."""
        if initial_records is not None:
            loaded = initial_records
        elif config.USERS_FILE.exists():
            try:
                loaded = json.loads(config.USERS_FILE.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                loaded = []
        else:
            loaded = []

        if isinstance(loaded, list) and loaded:
            if os.getenv("RENDER") == "true":
                admin_password = os.environ["ADMIN_PASSWORD"]
                production_users = []
                changed = False
                for user in loaded:
                    password_hash = user.get("password_hash", "")
                    if (
                        user.get("role") == "admin"
                        and _verify_password(password_hash, "admin123")
                    ):
                        user["password_hash"] = _hash_password(admin_password)
                        changed = True
                    elif (
                        user.get("role") == "client"
                        and _verify_password(password_hash, "farmer123")
                    ):
                        changed = True
                        continue
                    production_users.append(user)
                self.users = production_users
                if not any(user.get("role") == "admin" for user in self.users):
                    self.users.append(
                        {
                            "user_id": "USR-0001",
                            "name": "System Administrator",
                            "email": "admin@kisankinetic.in",
                            "username": "admin",
                            "role": "admin",
                            "farmer_id": "",
                            "password_hash": _hash_password(admin_password),
                            "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
                            "last_login": None,
                        }
                    )
                    changed = True
                if changed:
                    self._save_users()
            else:
                self.users = loaded
            return

        self.users = [
            {
                "user_id": "USR-0001",
                "name": "System Administrator",
                "email": "admin@kisankinetic.in",
                "username": "admin",
                "role": "admin",
                "farmer_id": "",
                "password_hash": _hash_password(
                    os.environ.get("ADMIN_PASSWORD", "admin123")
                ),
                "created_at": "2026-03-28T06:00:00+00:00",
                "last_login": None,
            },
        ]
        if os.getenv("RENDER") != "true":
            self.users.extend(
                [
                    {
                        "user_id": "USR-1001",
                        "name": "Arjun Deshmukh",
                        "email": "arjun.deshmukh@agri.in",
                        "username": "arjun",
                        "role": "client",
                        "farmer_id": "FRM-1001",
                        "password_hash": _hash_password("farmer123"),
                        "created_at": "2026-03-28T06:05:00+00:00",
                        "last_login": None,
                    },
                    {
                        "user_id": "USR-1002",
                        "name": "Harpreet Singh",
                        "email": "harpreet.singh@agri.in",
                        "username": "harpreet",
                        "role": "client",
                        "farmer_id": "FRM-1002",
                        "password_hash": _hash_password("farmer123"),
                        "created_at": "2026-03-28T06:10:00+00:00",
                        "last_login": None,
                    },
                ]
            )
        self._save_users()

    def _save_users(self) -> None:
        config.USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
        config.USERS_FILE.write_text(
            json.dumps(self.users, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self._persist_mongo_state()

    def auth_version(self, user_id: str) -> int | None:
        """Return the session version used to invalidate sessions after a reset."""
        with self._lock:
            user = next(
                (item for item in self.users if item.get("user_id") == user_id), None
            )
            return int(user.get("auth_version", 0)) if user else None

    @staticmethod
    def _public_user(user: dict) -> dict:
        return {
            "user_id": user["user_id"],
            "name": user["name"],
            "email": user["email"],
            "username": user["username"],
            "role": user["role"],
            "farmer_id": user.get("farmer_id", ""),
            "created_at": user.get("created_at", ""),
            "last_login": user.get("last_login"),
        }

    def list_user_summaries(self) -> list[dict]:
        """Return safe user records (without password hashes) for Admin oversight."""
        return [self._public_user(u) for u in self.users]

    def authenticate_user(self, identifier: str, password: str) -> dict | None:
        """Verify credentials by email or username and update last_login."""
        ident = identifier.strip().lower()
        if not ident or not password:
            return None
        with self._lock:
            for user in self.users:
                if (
                    user["email"].lower() == ident or user["username"].lower() == ident
                ) and _verify_password(user["password_hash"], password):
                    if _needs_password_rehash(user["password_hash"]):
                        user["password_hash"] = _hash_password(password)
                    user["last_login"] = datetime.now(UTC).isoformat(timespec="seconds")
                    self._save_users()
                    return self._public_user(user)
        return None

    def register_client_user(
        self, name: str, email: str, password: str, farmer_id: str = ""
    ) -> dict:
        """Register a new client account (role is always 'client')."""
        clean_name = name.strip()
        clean_email = email.strip().lower()
        if len(clean_name) < 2:
            raise ValidationError(["Full name must be at least 2 characters."])
        if "@" not in clean_email or "." not in clean_email:
            raise ValidationError(["Please enter a valid email address."])
        if len(password) < 6:
            raise ValidationError(["Password must be at least 6 characters."])

        with self._lock:
            if any(u["email"].lower() == clean_email for u in self.users):
                raise ValidationError(["An account with this email already exists."])
            clean_farmer_id = farmer_id.strip().upper()
            if clean_farmer_id:
                if not any(item.farmer_id == clean_farmer_id for item in self.farmers):
                    raise ValidationError(["Farmer ID must match an existing farmer profile."])
                if any(user.get("farmer_id") == clean_farmer_id for user in self.users):
                    raise ValidationError(["This farmer profile is already linked to a portal account."])
            max_num = max(
                (
                    int(u["user_id"].split("-")[1])
                    for u in self.users
                    if "-" in u["user_id"] and u["user_id"].split("-")[1].isdigit()
                ),
                default=1000,
            )
            base_username = clean_email.split("@")[0] or "client"
            existing_usernames = {u["username"].lower() for u in self.users}
            username = base_username
            suffix = 2
            while username.lower() in existing_usernames:
                username = f"{base_username}_{suffix}"
                suffix += 1
            new_user = {
                "user_id": f"USR-{max_num + 1}",
                "name": clean_name,
                "email": clean_email,
                "username": username,
                "role": "client",
                "farmer_id": clean_farmer_id,
                "password_hash": _hash_password(password),
                "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "last_login": datetime.now(UTC).isoformat(timespec="seconds"),
            }
            self.users.append(new_user)
            self._save_users()
            return self._public_user(new_user)

    def create_password_reset_token(self, email: str) -> tuple[str, str] | None:
        """Create a one-time, 30-minute reset token and persist only its digest."""
        clean_email = email.strip().lower()
        if not clean_email:
            return None
        with self._lock:
            user = next(
                (item for item in self.users if item["email"].lower() == clean_email),
                None,
            )
            if not user:
                return None
            token = secrets.token_urlsafe(32)
            user["password_reset_token_hash"] = hashlib.sha256(
                token.encode("utf-8")
            ).hexdigest()
            user["password_reset_expires_at"] = (
                datetime.now(UTC) + timedelta(minutes=30)
            ).isoformat()
            self._save_users()
            return token, user["email"]

    def clear_password_reset_token(self, email: str) -> None:
        """Invalidate a reset token when delivery fails."""
        clean_email = email.strip().lower()
        with self._lock:
            user = next(
                (item for item in self.users if item["email"].lower() == clean_email),
                None,
            )
            if user:
                user.pop("password_reset_token_hash", None)
                user.pop("password_reset_expires_at", None)
                self._save_users()

    def reset_password(self, token: str, new_password: str) -> bool:
        """Apply a valid one-time reset token and store only an Argon2id hash."""
        if len(new_password) < 12 or len(new_password) > 1024 or not token:
            return False
        candidate_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = datetime.now(UTC)
        with self._lock:
            for user in self.users:
                stored_hash = user.get("password_reset_token_hash", "")
                expires_at = user.get("password_reset_expires_at", "")
                if not stored_hash or not hmac.compare_digest(stored_hash, candidate_hash):
                    continue
                try:
                    if datetime.fromisoformat(expires_at) <= now:
                        user.pop("password_reset_token_hash", None)
                        user.pop("password_reset_expires_at", None)
                        self._save_users()
                        return False
                except (TypeError, ValueError):
                    return False
                user["password_hash"] = _hash_password(new_password)
                user["auth_version"] = int(user.get("auth_version", 0)) + 1
                user.pop("password_reset_token_hash", None)
                user.pop("password_reset_expires_at", None)
                self._save_users()
                return True
        return False

    def _load_client_activity(self, initial_records: list[dict] | None = None) -> None:
        """Load persisted client-side activity feed or initialize realistic seed entries."""
        if initial_records is not None:
            self.client_activity = initial_records
            return
        if config.CLIENT_ACTIVITY_FILE.exists():
            try:
                loaded = json.loads(
                    config.CLIENT_ACTIVITY_FILE.read_text(encoding="utf-8")
                )
                if isinstance(loaded, list):
                    self.client_activity = loaded
                    return
            except (OSError, json.JSONDecodeError):
                pass

        self.client_activity = [
            {
                "activity_id": "ACT-1004",
                "actor": "Arjun Deshmukh (FRM-1001)",
                "category": "Cultivation",
                "action": "Logged 68,800 kg Rabi Onion harvest on LND-2001 (Niphad)",
                "status": "Synced",
                "timestamp": "2026-03-28T09:15:00+00:00",
            },
            {
                "activity_id": "ACT-1003",
                "actor": "Harpreet Singh (FRM-1002)",
                "category": "Cultivation",
                "action": "Logged 22,400 kg Kharif Paddy harvest on LND-2002 (Ludhiana)",
                "status": "Synced",
                "timestamp": "2026-03-28T08:40:00+00:00",
            },
            {
                "activity_id": "ACT-1002",
                "actor": "Kavitha Rajan (FRM-1003)",
                "category": "Weather",
                "action": "Reviewed Thanjavur Kharif rainfall & soil pH 6.6 telemetry",
                "status": "Active",
                "timestamp": "2026-03-28T07:50:00+00:00",
            },
            {
                "activity_id": "ACT-1001",
                "actor": "Mahesh Patel (FRM-1004)",
                "category": "Market",
                "action": "Compared Indore Mandi vs Khanna Mandi Wheat rates (₹2,560/qtl)",
                "status": "Synced",
                "timestamp": "2026-03-28T06:30:00+00:00",
            },
        ]
        self._save_client_activity()

    def _save_client_activity(self) -> None:
        config.CLIENT_ACTIVITY_FILE.parent.mkdir(parents=True, exist_ok=True)
        config.CLIENT_ACTIVITY_FILE.write_text(
            json.dumps(self.client_activity[:60], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self._persist_mongo_state()

    def _load_dispatch_orders(self, initial_records: list[dict] | None = None) -> None:
        """Restore the dispatch ledger and reserve or deduct stock after a restart."""
        if initial_records is not None:
            loaded = initial_records
        else:
            try:
                loaded = json.loads(config.DISPATCH_ORDERS_FILE.read_text(encoding="utf-8"))
                if not isinstance(loaded, list):
                    loaded = []
            except (OSError, json.JSONDecodeError):
                loaded = []

        self.dispatch_orders = loaded
        reserved: dict[str, float] = {}
        for record in self.dispatch_orders:
            if record.get("status") == "Dispatched":
                code = str(record.get("crop_code", "")).upper()
                quantity = float(record.get("quantity_kg", 0))
                remaining = max(0.0, self.inventory.stock_by_crop.get(code, 0) - quantity)
                self.inventory.stock_by_crop[code] = round(remaining, 2)
                if remaining == 0:
                    self.inventory.available_crop_codes.discard(code)
                else:
                    self.inventory.available_crop_codes.add(code)
                self.inventory.transaction_stack.append(
                    {
                        "action": "DISPATCH",
                        "order_id": record.get("order_id", ""),
                        "crop_code": code,
                        "quantity_kg": quantity,
                        "note": f"Restored dispatch {record.get('order_id', '')}",
                        "timestamp": record.get("dispatched_at", record.get("created_at", "")),
                    }
                )
            elif record.get("status") in {"Pending", "Approved"}:
                order = DispatchOrder(
                    order_id=record["order_id"],
                    crop_code=record["crop_code"],
                    market_name=record["market_name"],
                    quantity_kg=float(record["quantity_kg"]),
                    created_at=record["created_at"],
                )
                self.inventory.dispatch_queue.append(order)
                reserved[order.crop_code] = reserved.get(order.crop_code, 0.0) + order.quantity_kg

        for code, quantity in reserved.items():
            if quantity > self.inventory.stock_by_crop.get(code, 0):
                raise ValueError(f"Persisted dispatch reservations exceed available {code} stock.")

    def _save_dispatch_orders(self) -> None:
        config.DISPATCH_ORDERS_FILE.parent.mkdir(parents=True, exist_ok=True)
        config.DISPATCH_ORDERS_FILE.write_text(
            json.dumps(self.dispatch_orders, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self._persist_mongo_state()

    def enqueue_dispatch(
        self,
        *,
        order_id: str,
        crop_code: str,
        market_name: str,
        quantity_kg: float,
        owner: dict,
    ) -> DispatchOrder:
        """Create an owned dispatch request, reserve stock, and persist it."""
        with self._lock:
            normalized_id = order_id.strip().upper()
            if any(item.get("order_id") == normalized_id for item in self.dispatch_orders):
                raise ValueError(f"Dispatch order {normalized_id} already exists.")
            code = crop_code.strip().upper()
            owner_id = owner["user_id"]
            if owner.get("role") == "admin":
                available_stock = self.inventory.stock_by_crop.get(code, 0.0)
                relevant_orders = self.dispatch_orders
            else:
                farmer_id = owner.get("farmer_id", "")
                available_stock = sum(
                    float(record.yield_kg)
                    for record in self.cultivations
                    if record.farmer_id == farmer_id and record.crop_code == code
                )
                available_stock -= sum(
                    float(item.get("quantity_kg", 0))
                    for item in self.dispatch_orders
                    if item.get("owner_id") == owner_id
                    and item.get("crop_code") == code
                    and item.get("status") == "Dispatched"
                )
                relevant_orders = [
                    item for item in self.dispatch_orders if item.get("owner_id") == owner_id
                ]
            reserved = sum(
                float(item.get("quantity_kg", 0))
                for item in relevant_orders
                if item.get("crop_code") == code
                and item.get("status") in {"Pending", "Approved"}
            )
            available = available_stock - reserved
            if quantity_kg > available:
                raise ValueError(
                    f"Insufficient unreserved stock for {code}: {max(0.0, available)} kg available, requested {quantity_kg} kg."
                )

            order = self.inventory.enqueue_dispatch(
                order_id=normalized_id,
                crop_code=code,
                market_name=market_name,
                quantity_kg=quantity_kg,
            )
            self.dispatch_orders.append(
                {
                    **order.to_dict(),
                    "owner_id": owner["user_id"],
                    "owner_name": owner["name"],
                    "status": "Pending",
                    "dispatched_at": None,
                }
            )
            self._save_dispatch_orders()
            return order

    def approve_activity(self, activity_id: str) -> dict | None:
        """Approve activity and advance an associated dispatch request."""
        with self._lock:
            for item in self.client_activity:
                if item.get("activity_id") == activity_id and item.get("status") == "Pending":
                    item["status"] = "Approved"
                    order_id = (item.get("metadata") or {}).get("order_id")
                    if order_id:
                        order = next(
                            (record for record in self.dispatch_orders if record.get("order_id") == order_id),
                            None,
                        )
                        if order and order.get("status") == "Pending":
                            order["status"] = "Approved"
                            order["approved_at"] = datetime.now(UTC).isoformat(timespec="seconds")
                            self._save_dispatch_orders()
                    self._save_client_activity()
                    return item
        return None

    def reject_activity(self, activity_id: str, reason: str = "") -> dict | None:
        """Reject a pending activity and release any linked dispatch reservation."""
        with self._lock:
            for item in self.client_activity:
                if item.get("activity_id") == activity_id and item.get("status") == "Pending":
                    item["status"] = "Rejected"
                    if reason.strip():
                        item["rejection_reason"] = reason.strip()
                    order_id = (item.get("metadata") or {}).get("order_id")
                    if order_id:
                        self._remove_from_dispatch_queue(order_id)
                        order = next(
                            (r for r in self.dispatch_orders if r.get("order_id") == order_id),
                            None,
                        )
                        if order and order.get("status") in {"Pending", "Approved"}:
                            order["status"] = "Rejected"
                            order["rejected_at"] = datetime.now(UTC).isoformat(timespec="seconds")
                            if reason.strip():
                                order["rejection_reason"] = reason.strip()
                            self._save_dispatch_orders()
                    self._save_client_activity()
                    return item
        return None

    def _remove_from_dispatch_queue(self, order_id: str) -> None:
        remaining = [o for o in self.inventory.dispatch_queue if o.order_id != order_id]
        self.inventory.dispatch_queue.clear()
        self.inventory.dispatch_queue.extend(remaining)

    def cancel_dispatch(self, order_id: str, owner: dict) -> dict:
        """Allow the booking owner (or admin) to cancel a still-pending dispatch request."""
        normalized_id = order_id.strip().upper()
        with self._lock:
            record = next(
                (item for item in self.dispatch_orders if item.get("order_id") == normalized_id),
                None,
            )
            if not record:
                raise ValueError(f"Dispatch order {normalized_id} not found.")
            if owner.get("role") != "admin" and record.get("owner_id") != owner.get("user_id"):
                raise PermissionError("You can only cancel your own dispatch requests.")
            if record.get("status") != "Pending":
                raise ValueError(
                    f"Dispatch {normalized_id} cannot be cancelled (status: {record.get('status')})."
                )
            record["status"] = "Cancelled"
            record["cancelled_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            self._remove_from_dispatch_queue(normalized_id)
            for act in self.client_activity:
                if (act.get("metadata") or {}).get("order_id") == normalized_id and act.get("status") == "Pending":
                    act["status"] = "Cancelled"
            self._save_dispatch_orders()
            self._save_client_activity()
            return record

    def undo_last_transaction(self) -> dict | None:
        """Pop the LIFO inventory stack and persist any reverted dispatch state."""
        with self._lock:
            reverted = self.inventory.undo_last_transaction()
            if not reverted:
                return None
            if reverted.get("action") == "DISPATCH":
                order_id = reverted.get("order_id", "")
                record = next(
                    (item for item in self.dispatch_orders if item.get("order_id") == order_id),
                    None,
                )
                if record and record.get("status") == "Dispatched":
                    record["status"] = "Approved"
                    record["dispatched_at"] = None
                    self.inventory.dispatch_queue.appendleft(
                        DispatchOrder(
                            order_id=record["order_id"],
                            crop_code=record["crop_code"],
                            market_name=record["market_name"],
                            quantity_kg=float(record["quantity_kg"]),
                            created_at=record["created_at"],
                        )
                    )
                    self._save_dispatch_orders()
            return reverted

    def process_next_dispatch(self) -> DispatchOrder | None:
        """Ship the oldest approved order, persist status, and deduct inventory."""
        with self._lock:
            if not self.inventory.dispatch_queue:
                return None
            order = self.inventory.dispatch_queue[0]
            record = next(
                (item for item in self.dispatch_orders if item.get("order_id") == order.order_id),
                None,
            )
            if not record or record.get("status") != "Approved":
                raise ValueError(f"Dispatch {order.order_id} must be approved before it can ship.")
            processed = self.inventory.process_next_dispatch()
            record["status"] = "Dispatched"
            record["dispatched_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            self._save_dispatch_orders()
            return processed

    def link_user_to_farmer(self, user_id: str, farmer_id: str) -> dict | None:
        """Attach a client account to one farmer profile for tenant scoping."""
        with self._lock:
            user = next((item for item in self.users if item.get("user_id") == user_id), None)
            if not user:
                return None
            if user.get("farmer_id") and user["farmer_id"] != farmer_id:
                raise ValueError("This client account is already linked to another farmer profile.")
            user["farmer_id"] = farmer_id
            self._save_users()
            return self._public_user(user)

    def log_activity(
        self,
        actor: str,
        action: str,
        category: str = "Client",
        status: str = "Synced",
        metadata: dict | None = None,
    ) -> dict:
        """Record a client or admin action for real-time oversight on the Admin Dashboard."""
        with self._lock:
            max_num = max(
                (
                    int(item["activity_id"].split("-")[1])
                    for item in self.client_activity
                    if "-" in str(item.get("activity_id", ""))
                    and item["activity_id"].split("-")[1].isdigit()
                ),
                default=1000,
            )
            entry = {
                "activity_id": f"ACT-{max_num + 1}",
                "actor": actor.strip() or "Client Portal User",
                "category": category,
                "action": action,
                "status": status,
                "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
            }
            if metadata:
                entry["metadata"] = metadata
            self.client_activity.insert(0, entry)
            self.client_activity = self.client_activity[:60]
            self._save_client_activity()
            return entry

    def to_raw_dict(self) -> dict[str, list[dict]]:
        """Convert all in-memory domain objects into serializable dictionaries."""
        return {
            "farmers": [item.to_dict() for item in self.farmers],
            "lands": [item.to_dict() for item in self.lands],
            "crops": [item.to_dict() for item in self.crops],
            "cultivations": [item.to_dict() for item in self.cultivations],
            "weather_soil": [item.to_dict() for item in self.weather_soil],
            "market_prices": [item.to_dict() for item in self.market_prices],
        }

    def sync_all_formats(self) -> dict[str, str]:
        """Persist all datasets simultaneously into CSV, JSON, Text, and Binary (pickle + struct)."""
        with self._lock:
            raw = self.to_raw_dict()
            for key, path in config.CSV_FILES.items():
                write_csv_records(path, config.CSV_SCHEMAS[key], raw[key])
            write_json_records(config.JSON_DATA_FILE, raw)
            write_text_summary(config.TEXT_SUMMARY_FILE, raw)
            save_pickle(config.PICKLE_DATA_FILE, raw)
            save_market_struct(config.STRUCT_MARKET_FILE, raw["market_prices"])
            self._persist_mongo_state()
            return {
                "csv": str(config.DATA_DIR),
                "json": str(config.JSON_DATA_FILE),
                "txt": str(config.TEXT_SUMMARY_FILE),
                "pickle": str(config.PICKLE_DATA_FILE),
                "binary_struct": str(config.STRUCT_MARKET_FILE),
            }

    def _persist_mongo_state(self) -> None:
        """Persist the complete current state to MongoDB when configured."""
        if not getattr(self, "mongo_store", None) or getattr(self, "_initializing", False):
            return
        with self._lock:
            state = self.to_raw_dict()
            state["users"] = self.users
            state["client_activity"] = self.client_activity[:60]
            state["dispatch_orders"] = self.dispatch_orders
            self.mongo_store.save_state(state)

    def add_farmer(self, payload: dict) -> Farmer:
        ok, errors = validate_farmer_payload(payload)
        if not ok:
            raise ValidationError(errors)
        farmer = Farmer.from_dict(payload)
        with self._lock:
            if any(f.farmer_id == farmer.farmer_id for f in self.farmers):
                raise ValidationError([f"Farmer ID {farmer.farmer_id} already exists."])
            self.farmers.append(farmer)
            self.sync_all_formats()
        return farmer

    def update_farmer(self, farmer_id: str, payload: dict) -> Farmer:
        """Update an existing farmer profile and sync all storage formats."""
        target_id = farmer_id.strip().upper()
        with self._lock:
            idx = next(
                (i for i, f in enumerate(self.farmers) if f.farmer_id == target_id),
                None,
            )
            if idx is None:
                raise ValidationError([f"Farmer ID {target_id} not found."])
            merged = {**self.farmers[idx].to_dict(), **payload, "farmer_id": target_id}
            ok, errors = validate_farmer_payload(merged)
            if not ok:
                raise ValidationError(errors)
            updated = Farmer.from_dict(merged)
            self.farmers[idx] = updated
            self.sync_all_formats()
            return updated

    def add_land(self, payload: dict) -> LandParcel:
        ok, errors = validate_land_payload(payload)
        if not ok:
            raise ValidationError(errors)
        land = LandParcel.from_dict(payload)
        with self._lock:
            if not any(f.farmer_id == land.farmer_id for f in self.farmers):
                raise ValidationError([f"Farmer ID {land.farmer_id} does not exist."])
            if any(item.land_id == land.land_id for item in self.lands):
                raise ValidationError([f"Land ID {land.land_id} already exists."])
            self.lands.append(land)
            self.sync_all_formats()
        return land

    def add_crop(self, payload: dict) -> Crop:
        ok, errors = validate_crop_payload(payload)
        if not ok:
            raise ValidationError(errors)
        crop = Crop.from_dict(payload)
        with self._lock:
            if any(c.crop_code == crop.crop_code for c in self.crops):
                raise ValidationError([f"Crop code {crop.crop_code} already exists."])
            self.crops.append(crop)
            self.sync_all_formats()
        return crop

    def add_cultivation(self, payload: dict) -> CultivationRecord:
        ok, errors = validate_cultivation_payload(payload)
        if not ok:
            raise ValidationError(errors)
        rec = CultivationRecord.from_dict(payload)
        with self._lock:
            if any(c.record_id == rec.record_id for c in self.cultivations):
                raise ValidationError([f"Record ID {rec.record_id} already exists."])
            if not any(f.farmer_id == rec.farmer_id for f in self.farmers):
                raise ValidationError([f"Farmer ID {rec.farmer_id} does not exist."])
            land = next((l for l in self.lands if l.land_id == rec.land_id), None)
            if not land:
                raise ValidationError([f"Land ID {rec.land_id} does not exist."])
            if land.farmer_id != rec.farmer_id:
                raise ValidationError(
                    [f"Land {rec.land_id} belongs to {land.farmer_id}, not {rec.farmer_id}."]
                )
            if not any(c.crop_code == rec.crop_code for c in self.crops):
                raise ValidationError([f"Crop code {rec.crop_code} does not exist in catalog."])
            if rec.area_planted_ha > land.area_hectares:
                raise ValidationError(
                    [
                        f"Planted area ({rec.area_planted_ha} ha) exceeds parcel "
                        f"{land.land_id} area ({land.area_hectares} ha)."
                    ]
                )
            self.cultivations.append(rec)
            self.inventory.add_stock(
                rec.crop_code, rec.yield_kg, note=f"Harvest {rec.record_id}"
            )
            self.sync_all_formats()
        return rec

    def add_weather_soil(self, payload: dict) -> WeatherSoilRecord:
        ok, errors = validate_weather_payload(payload)
        if not ok:
            raise ValidationError(errors)
        obs = WeatherSoilRecord.from_dict(payload)
        with self._lock:
            if any(w.observation_id == obs.observation_id for w in self.weather_soil):
                raise ValidationError(
                    [f"Observation ID {obs.observation_id} already exists."]
                )
            self.weather_soil.append(obs)
            self.sync_all_formats()
        return obs

    def add_market_price(self, payload: dict) -> MarketPriceRecord:
        ok, errors = validate_market_payload(payload)
        if not ok:
            raise ValidationError(errors)
        price = MarketPriceRecord.from_dict(payload)
        with self._lock:
            if any(p.price_id == price.price_id for p in self.market_prices):
                raise ValidationError([f"Price ID {price.price_id} already exists."])
            self.market_prices.append(price)
            self.inventory.price_index.setdefault(price.crop_code, []).append(
                price.to_dict()
            )
            self.inventory.active_markets.add(price.market_name)
            self.inventory.available_crop_codes.add(price.crop_code)
            self.sync_all_formats()
        return price

    def upsert_scraped_market_prices(self, rows: list[dict]) -> dict[str, int]:
        """Insert scraped mandi prices with unique IDs or refresh same-day rates."""
        added = 0
        updated = 0
        rejected = 0
        with self._lock:
            max_num = max(
                (
                    int(p.price_id.split("-")[1])
                    for p in self.market_prices
                    if "-" in p.price_id and p.price_id.split("-")[1].isdigit()
                ),
                default=5000,
            )
            existing_ids = {p.price_id for p in self.market_prices}

            for row in rows:
                candidate = dict(row)
                crop_code = str(candidate.get("crop_code", "")).strip().upper()
                market_name = str(candidate.get("market_name", "")).strip()
                recorded_date = str(candidate.get("recorded_date", "")).strip()
                source = str(candidate.get("source", "scraper")).strip()

                match = next(
                    (
                        p
                        for p in self.market_prices
                        if p.crop_code == crop_code
                        and p.market_name.casefold() == market_name.casefold()
                        and p.recorded_date == recorded_date
                        and p.source == source
                    ),
                    None,
                )
                if match is not None:
                    candidate["price_id"] = match.price_id
                    ok, _ = validate_market_payload(candidate)
                    if not ok:
                        rejected += 1
                        continue
                    fresh = MarketPriceRecord.from_dict(candidate)
                    if (
                        fresh.price_per_quintal != match.price_per_quintal
                        or fresh.arrivals_tonnes != match.arrivals_tonnes
                    ):
                        match.price_per_quintal = fresh.price_per_quintal
                        match.arrivals_tonnes = fresh.arrivals_tonnes
                        updated += 1
                    continue

                if not candidate.get("price_id") or str(candidate["price_id"]).strip().upper() in existing_ids:
                    max_num += 1
                    while f"PRC-{max_num}" in existing_ids:
                        max_num += 1
                    candidate["price_id"] = f"PRC-{max_num}"

                ok, _ = validate_market_payload(candidate)
                if not ok:
                    rejected += 1
                    continue
                price = MarketPriceRecord.from_dict(candidate)
                self.market_prices.append(price)
                existing_ids.add(price.price_id)
                added += 1

            if added or updated:
                self.inventory.price_index.clear()
                self.inventory.active_markets.clear()
                for price in self.market_prices:
                    item = price.to_dict()
                    self.inventory.price_index.setdefault(price.crop_code, []).append(item)
                    self.inventory.active_markets.add(price.market_name)
                    self.inventory.available_crop_codes.add(price.crop_code)
                self.sync_all_formats()

        return {"added": added, "updated": updated, "rejected": rejected}

    def read_binary_market_preview(self) -> list[dict]:
        """Read directly from the struct-packed binary market file for verification/demo."""
        return load_market_struct(config.STRUCT_MARKET_FILE)
