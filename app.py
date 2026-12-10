"""Flask Web Application Entry Point (Render Start Command: gunicorn app:app)."""

import csv
import hashlib
import io
import json
import os
import smtplib
import threading
import time
import zipfile
from email.message import EmailMessage
from functools import wraps
from types import SimpleNamespace

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.middleware.proxy_fix import ProxyFix

import config
from analysis import (
    analyze_crop_yields,
    analyze_market_prices,
    analyze_weather_and_soil,
    correlate_weather_with_yield,
)
from reports import (
    build_crop_wise_report,
    build_market_wise_report,
    build_season_wise_report,
    generate_matplotlib_charts,
)
from scraper import fetch_agri_advisories, fetch_live_weather, fetch_market_prices
from storage import AgriDataManager
from validators import ValidationError

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.secret_key = os.environ.get("SECRET_KEY", "smart-agri-group6-dev-key")


def _static_asset_version() -> str:
    """Return a content-based URL version so browsers fetch each deployed bundle."""
    digest = hashlib.sha256()
    for filename in ("react/app.js", "react/app.css"):
        try:
            with open(os.path.join(app.static_folder, filename), "rb") as asset:
                digest.update(asset.read())
        except OSError:
            # Keep local development usable before the frontend has been built.
            digest.update(filename.encode("utf-8"))
    return digest.hexdigest()[:12]


@app.context_processor
def _inject_asset_version() -> dict:
    return {"asset_version": _static_asset_version()}


app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("RENDER") == "true",
)
if os.getenv("RENDER") == "true":
    if len(os.getenv("SECRET_KEY", "")) < 32:
        raise RuntimeError("Set SECRET_KEY to a unique value of at least 32 characters in Render.")
    if len(os.getenv("ADMIN_PASSWORD", "")) < 16:
        raise RuntimeError("Set ADMIN_PASSWORD to a unique value of at least 16 characters in Render.")

data_manager = AgriDataManager()
if not config.STRUCT_MARKET_FILE.exists() or not config.PICKLE_DATA_FILE.exists():
    data_manager.sync_all_formats()


@app.before_request
def _begin_persistence_batch():
    data_manager.begin_persistence_batch()


@app.after_request
def _finish_persistence_batch(response):
    try:
        data_manager.end_persistence_batch()
    except Exception:
        app.logger.exception("MongoDB persistence failed while completing the request")
        return jsonify({"ok": False, "error": "Unable to persist this change. Please retry."}), 503
    return response


_reset_request_lock = threading.Lock()
_reset_request_times: dict[str, list[float]] = {}


def _current_user() -> dict | None:
    user = session.get("user")
    if not isinstance(user, dict):
        return None
    expected_version = data_manager.auth_version(str(user.get("user_id", "")))
    if expected_version is None or session.get("auth_version") != expected_version:
        session.clear()
        return None
    return user


def _require_login_page(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not _current_user():
            return redirect(url_for("login_page"))
        return fn(*args, **kwargs)

    return wrapper


def _require_admin_page(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = _current_user()
        if not user:
            return redirect(url_for("login_page"))
        if user.get("role") != "admin":
            return redirect(url_for("client_dashboard"))
        return fn(*args, **kwargs)

    return wrapper


def _require_login_api(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not _current_user():
            return jsonify({"ok": False, "error": "Authentication required."}), 401
        return fn(*args, **kwargs)

    return wrapper


def _require_admin_api(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = _current_user()
        if not user:
            return jsonify({"ok": False, "error": "Authentication required."}), 401
        if user.get("role") != "admin":
            return jsonify({"ok": False, "error": "Admin access required."}), 403
        return fn(*args, **kwargs)

    return wrapper


def _client_owns_farmer(farmer_id: str) -> bool:
    user = _current_user()
    linked_farmer_id = str(user.get("farmer_id", "")).strip().upper() if user else ""
    return bool(
        user
        and (
            user.get("role") == "admin"
            or (linked_farmer_id and linked_farmer_id == farmer_id.strip().upper())
        )
    )


def _build_public_payload(initial_path: str = "/") -> dict:
    """Return safe public website payload without exposing private client/admin dashboards."""
    yield_summary = analyze_crop_yields(data_manager.cultivations, data_manager.crops)
    market_summary = analyze_market_prices(data_manager.market_prices)
    weather_feed = fetch_live_weather(force_refresh=False)
    advisories = fetch_agri_advisories()

    return {
        "user": None,
        "initial_path": initial_path,
        "kpis": yield_summary["kpis"],
        "counts": {
            "farmers": len(data_manager.farmers),
            "lands": len(data_manager.lands),
            "crops": len(data_manager.crops),
            "active_markets": len(data_manager.inventory.active_markets),
        },
        "crops": [c.to_dict() for c in data_manager.crops],
        "recommendations": market_summary["recommendations"],
        "weather_feed": weather_feed,
        "advisories": advisories["data"],
        "advisory_source": advisories.get("source", "unknown"),
        "advisory_cached_at": advisories.get("cached_at"),
    }


def _build_client_scope(user: dict) -> dict:
    """Collect the farm-scoped records and report manager for a client user."""
    farmer_id = str(user.get("farmer_id", "")).strip().upper()
    own_farmers = [
        item for item in data_manager.farmers
        if item.farmer_id.strip().upper() == farmer_id and farmer_id
    ]
    own_lands = [
        item for item in data_manager.lands
        if item.farmer_id.strip().upper() == farmer_id and farmer_id
    ]
    own_cultivations = [
        item for item in data_manager.cultivations
        if item.farmer_id.strip().upper() == farmer_id and farmer_id
    ]
    own_districts = {item.district.casefold() for item in own_farmers}
    own_weather = [
        item
        for item in data_manager.weather_soil
        if item.district.casefold() in own_districts
    ]
    own_inventory = SimpleNamespace(
        stock_by_crop={
            code: max(0.0, sum(
                float(item.yield_kg)
                for item in own_cultivations
                if item.crop_code == code
            ) - sum(
                float(order.get("quantity_kg", 0))
                for order in data_manager.dispatch_orders
                if order.get("owner_id") == user["user_id"]
                and order.get("status") in {"Pending", "Approved", "Dispatched"}
                and order.get("crop_code") == code
            ))
            for code in {item.crop_code for item in own_cultivations}
        }
    )
    own_report_manager = SimpleNamespace(
        cultivations=own_cultivations,
        crops=data_manager.crops,
        weather_soil=own_weather,
        market_prices=data_manager.market_prices,
        inventory=own_inventory,
    )
    return {
        "farmers": own_farmers,
        "lands": own_lands,
        "cultivations": own_cultivations,
        "weather_soil": own_weather,
        "inventory": own_inventory,
        "report_manager": own_report_manager,
    }


def _generate_user_charts(user: dict, report_manager=None) -> dict[str, str]:
    """Generate tenant-scoped Matplotlib charts and attach a cache-busting version."""
    manager = (
        data_manager
        if user.get("role") == "admin"
        else (report_manager or _build_client_scope(user)["report_manager"])
    )
    charts = generate_matplotlib_charts(manager, tenant_key=str(user["user_id"]))
    version = time.time_ns()
    return {key: f"{filename}?v={version}" for key, filename in charts.items()}


def _build_bootstrap_payload(
    include_charts: bool = False, initial_path: str = "/"
) -> dict:
    """Assemble role-appropriate data for Public Website, Client Dashboard, or Admin Dashboard."""
    user = _current_user()
    if not user:
        return _build_public_payload(initial_path=initial_path)

    yield_summary = analyze_crop_yields(data_manager.cultivations, data_manager.crops)
    weather_stats = analyze_weather_and_soil(data_manager.weather_soil)
    correlation = correlate_weather_with_yield(
        data_manager.cultivations, data_manager.weather_soil
    )
    market_summary = analyze_market_prices(data_manager.market_prices)
    weather_feed = fetch_live_weather(force_refresh=False)
    advisories = fetch_agri_advisories()
    charts = {
        "crop_chart": "crop_yield_chart.png",
        "season_chart": "season_production_chart.png",
        "market_chart": "market_price_chart.png",
    }

    payload = {
        "user": user,
        "initial_path": initial_path,
        "kpis": yield_summary["kpis"],
        "counts": {
            "farmers": len(data_manager.farmers),
            "lands": len(data_manager.lands),
            "crops": len(data_manager.crops),
            "cultivations": len(data_manager.cultivations),
            "weather_soil": len(data_manager.weather_soil),
            "market_prices": len(data_manager.market_prices),
            "active_markets": len(data_manager.inventory.active_markets),
            "pending_dispatches": len(data_manager.inventory.dispatch_queue),
            "pending_approvals": sum(
                1
                for item in data_manager.client_activity
                if item.get("status") == "Pending"
            ),
        },
        "farmers": [f.to_dict() for f in data_manager.farmers],
        "lands": [land.to_dict() for land in data_manager.lands],
        "crops": [c.to_dict() for c in data_manager.crops],
        "cultivations": [
            {**c.to_dict(), "yield_per_hectare_kg": c.yield_per_hectare_kg}
            for c in data_manager.cultivations
        ],
        "weather_soil": [w.to_dict() for w in data_manager.weather_soil],
        "market_prices": [m.to_dict() for m in data_manager.market_prices],
        "inventory": data_manager.inventory.snapshot(),
        "recommendations": market_summary["recommendations"],
        "weather_feed": weather_feed,
        "advisories": advisories["data"],
        "advisory_source": advisories.get("source", "unknown"),
        "advisory_cached_at": advisories.get("cached_at"),
        "analytics": {
            "yield_data": yield_summary,
            "weather_data": weather_stats,
            "correlation": correlation,
            "market_data": market_summary,
        },
        "reports": {
            "crop_report": build_crop_wise_report(data_manager),
            "season_report": build_season_wise_report(data_manager),
            "market_report": build_market_wise_report(data_manager),
            "binary_preview": data_manager.read_binary_market_preview()[:8],
            "charts": charts,
        },
    }

    if user.get("role") == "admin":
        if include_charts:
            payload["reports"]["charts"] = _generate_user_charts(user)
        payload["dispatches"] = data_manager.dispatch_orders
        payload["client_activity"] = data_manager.client_activity
        payload["users"] = data_manager.list_user_summaries()
        payload["storage_status"] = [
            {"format": "CSV Tables", "path": "data/*.csv", "status": "Synced"},
            {
                "format": "JSON Snapshot",
                "path": "data/agri_records.json",
                "status": "Synced",
            },
            {
                "format": "Plain-Text Ledger",
                "path": "data/agri_summary.txt",
                "status": "Synced",
            },
            {
                "format": "Binary (Pickle + Struct)",
                "path": "data/market_records.bin",
                "status": "Synced",
            },
        ]
    else:
        scope = _build_client_scope(user)
        own_farmers = scope["farmers"]
        own_lands = scope["lands"]
        own_cultivations = scope["cultivations"]
        own_weather = scope["weather_soil"]
        own_inventory = scope["inventory"]
        own_report_manager = scope["report_manager"]
        own_yield_summary = analyze_crop_yields(own_cultivations, data_manager.crops)
        payload["farmers"] = [item.to_dict() for item in own_farmers]
        payload["lands"] = [item.to_dict() for item in own_lands]
        payload["cultivations"] = [
            {**item.to_dict(), "yield_per_hectare_kg": item.yield_per_hectare_kg}
            for item in own_cultivations
        ]
        payload["weather_soil"] = [item.to_dict() for item in own_weather]
        payload["kpis"] = own_yield_summary["kpis"]
        payload["analytics"]["yield_data"] = own_yield_summary
        payload["analytics"]["weather_data"] = analyze_weather_and_soil(own_weather)
        payload["analytics"]["correlation"] = correlate_weather_with_yield(
            own_cultivations, own_weather
        )
        payload["reports"]["crop_report"] = build_crop_wise_report(own_report_manager)
        payload["reports"]["season_report"] = build_season_wise_report(own_report_manager)
        if include_charts:
            payload["reports"]["charts"] = _generate_user_charts(
                user, own_report_manager
            )
        payload["counts"].update(
            farmers=len(own_farmers),
            lands=len(own_lands),
            cultivations=len(own_cultivations),
            weather_soil=len(own_weather),
            pending_dispatches=sum(
                item.get("owner_id") == user["user_id"]
                and item.get("status") in {"Pending", "Approved"}
                for item in data_manager.dispatch_orders
            ),
        )
        payload["dispatches"] = [
            item
            for item in data_manager.dispatch_orders
            if item.get("owner_id") == user["user_id"]
        ]
        payload["inventory"]["stock_by_crop"] = own_inventory.stock_by_crop
        payload["inventory"]["available_crop_codes"] = sorted(
            code for code, quantity in own_inventory.stock_by_crop.items() if quantity > 0
        )
        own_order_ids = {item["order_id"] for item in payload["dispatches"]}
        payload["inventory"]["dispatch_queue"] = [
            item
            for item in payload["inventory"]["dispatch_queue"]
            if item.get("order_id") in own_order_ids
        ]
        payload["inventory"]["recent_stack"] = []

    return payload


def _render_spa(include_charts: bool = False):
    payload = _build_bootstrap_payload(
        include_charts=include_charts, initial_path=request.path
    )
    return render_template("react_app.html", initial_state=payload)


@app.route("/")
def index():
    """Proper public landing website (no dashboards exposed prior to login)."""
    return _render_spa()


@app.route("/login")
def login_page():
    """Dedicated sign-in page."""
    user = _current_user()
    if user:
        return redirect(
            url_for("admin_page" if user.get("role") == "admin" else "client_dashboard")
        )
    return _render_spa()


@app.route("/register")
def register_page():
    """Dedicated client registration page."""
    user = _current_user()
    if user:
        return redirect(
            url_for("admin_page" if user.get("role") == "admin" else "client_dashboard")
        )
    return _render_spa()


@app.route("/reset-password")
def reset_password_page():
    """Render the password reset form linked from the account email."""
    response = _render_spa()
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.route("/dashboard")
@_require_login_page
def client_dashboard():
    """Authenticated client dashboard."""
    return _render_spa()


@app.route("/admin")
@_require_admin_page
def admin_page():
    """Authenticated Admin dashboard showing all system datasets and client-side activity."""
    return _render_spa(include_charts=True)


@app.route("/farmers", methods=["GET", "POST"])
@_require_login_page
def farmers_page():
    """Manage farmer profiles and agricultural land parcels."""
    if request.method == "POST":
        action = request.form.get("action", "add_farmer")
        if action == "add_farmer" and _current_user().get("role") != "admin" and _current_user().get("farmer_id"):
            return "This account can only manage its linked farmer profile.", 403
        try:
            if action == "add_farmer":
                form_data = request.form.to_dict()
                current_user = _current_user()
                if (
                    current_user["role"] == "client"
                    and current_user.get("farmer_id")
                    and not _client_owns_farmer(form_data.get("farmer_id", ""))
                ):
                    flash("This account can only manage its linked farmer profile.", "error")
                    return redirect(url_for("farmers_page"))
                farmer = data_manager.add_farmer(form_data)
                if current_user["role"] == "client" and not current_user.get("farmer_id"):
                    session["user"] = data_manager.link_user_to_farmer(
                        current_user["user_id"], farmer.farmer_id
                    )
                data_manager.log_activity(
                    f"{farmer.name} ({farmer.farmer_id})",
                    f"Registered farmer profile from {farmer.district}, {farmer.state}",
                    category="Farmer",
                    status="Synced",
                )
                flash(
                    f"Farmer {farmer.farmer_id} ({farmer.name}) saved across all 4 formats.",
                    "success",
                )
            elif action == "add_land":
                if not _client_owns_farmer(request.form.get("farmer_id", "")):
                    flash("This account can only manage its linked farmer profile.", "error")
                    return redirect(url_for("farmers_page"))
                land = data_manager.add_land(request.form.to_dict())
                data_manager.log_activity(
                    f"Farmer {land.farmer_id}",
                    f"Mapped land parcel {land.land_id} ({land.area_hectares} ha, {land.soil_type})",
                    category="Land",
                    status="Synced",
                )
                flash(
                    f"Land parcel {land.land_id} linked to {land.farmer_id}.", "success"
                )
        except ValidationError as exc:
            flash(f"Validation failed: {exc}", "error")
        return redirect(url_for("farmers_page"))

    return _render_spa()


@app.route("/crops", methods=["GET", "POST"])
@_require_login_page
def crops_page():
    """Manage crop catalog, cultivation records, and inventory stack/queue."""
    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "add_crop" and _current_user().get("role") != "admin":
            return "Admin access required to change the crop catalog.", 403
        try:
            if action == "add_crop":
                crop = data_manager.add_crop(request.form.to_dict())
                data_manager.log_activity(
                    _current_user()["name"],
                    f"Added crop {crop.crop_code} ({crop.crop_name})",
                    category="Crop",
                    status="Synced",
                )
                flash(f"Crop {crop.crop_code} ({crop.crop_name}) added.", "success")
            elif action == "add_cultivation":
                if not _client_owns_farmer(request.form.get("farmer_id", "")):
                    flash("This account can only manage its linked farmer profile.", "error")
                    return redirect(url_for("crops_page"))
                rec = data_manager.add_cultivation(request.form.to_dict())
                data_manager.log_activity(
                    f"Farmer {rec.farmer_id}",
                    f"Logged {rec.record_id} ({rec.yield_kg} kg {rec.crop_code})",
                    category="Cultivation",
                    status="Synced",
                )
                flash(
                    f"Cultivation {rec.record_id} recorded & added {rec.yield_kg} kg to inventory.",
                    "success",
                )
            elif action == "enqueue_dispatch":
                order = data_manager.inventory.enqueue_dispatch(
                    order_id=request.form.get("order_id", ""),
                    crop_code=request.form.get("crop_code", ""),
                    market_name=request.form.get("market_name", ""),
                    quantity_kg=float(request.form.get("quantity_kg", 0)),
                    owner=_current_user(),
                )
                data_manager.log_activity(
                    _current_user()["name"],
                    f"Booked {order.order_id}: {order.quantity_kg} kg {order.crop_code} -> {order.market_name}",
                    category="Booking",
                    status="Pending",
                )
                flash(
                    f"Queued dispatch {order.order_id} ({order.quantity_kg} kg -> {order.market_name}).",
                    "success",
                )
        except (ValidationError, ValueError) as exc:
            flash(f"Action failed: {exc}", "error")
        return redirect(url_for("crops_page"))

    return _render_spa()


@app.route("/weather", methods=["GET", "POST"])
@_require_login_page
def weather_page():
    """Record rainfall, temperature, and soil NPK/pH telemetry plus live weather feed."""
    if request.method == "POST":
        action = request.form.get("action", "add_weather")
        if action == "refresh_live":
            feed = fetch_live_weather(force_refresh=True)
            data_manager.log_activity(
                _current_user()["name"],
                f"Refreshed live Open-Meteo telemetry ({feed['source']})",
                category="Weather",
                status="Active",
            )
            flash(f"Weather feed refreshed from source: {feed['source']}.", "info")
            return redirect(url_for("weather_page"))
        if _current_user().get("role") != "admin":
            return "Admin access required to publish weather and soil observations.", 403
        try:
            obs = data_manager.add_weather_soil(request.form.to_dict())
            data_manager.log_activity(
                f"Station {obs.district}",
                f"Recorded {obs.observation_id} (pH {obs.soil_ph}, {obs.rainfall_mm} mm)",
                category="Weather",
                status="Synced",
            )
            flash(f"Observation {obs.observation_id} saved.", "success")
        except ValidationError as exc:
            flash(f"Validation failed: {exc}", "error")
        return redirect(url_for("weather_page"))

    return _render_spa()


@app.route("/market-prices", methods=["GET", "POST"])
@_require_login_page
def market_page():
    """Maintain market price records and run permitted web extraction."""
    if request.method == "POST":
        if _current_user().get("role") != "admin":
            return "Admin access required to publish or import market prices.", 403
        action = request.form.get("action", "add_price")
        if action == "scrape_prices":
            custom_url = request.form.get("source_url", "").strip() or None
            try:
                scraped = fetch_market_prices(
                    source_url=custom_url, force_refresh=True
                )
            except Exception:
                app.logger.exception("Market price scrape failed")
                flash(
                    "Price import failed unexpectedly. No records were imported; check the server logs and try again.",
                    "error",
                )
                return redirect(url_for("market_page"))

            added = 0
            rejected = 0
            for item in scraped["data"]:
                try:
                    data_manager.add_market_price(item)
                    added += 1
                except ValidationError:
                    rejected += 1

            data_manager.log_activity(
                _current_user()["name"],
                f"Extracted {len(scraped['data'])} prices from {scraped['source']} ({added} new)",
                category="Market",
                status="Synced" if added else "Warning",
            )
            if scraped.get("fallback"):
                flash(
                    f"{scraped['message']} Imported {added} sample-feed records instead. "
                    "These are demonstration data, not prices from the requested source.",
                    "warning",
                )
            elif added == 0:
                flash(
                    f"No new prices were imported from '{scraped['source']}'. "
                    f"{rejected} extracted records failed validation or were duplicates.",
                    "warning",
                )
            else:
                details = []
                if rejected:
                    details.append(f"{rejected} rejected or duplicate")
                if scraped.get("invalid_rows"):
                    details.append(f"{scraped['invalid_rows']} malformed source rows skipped")
                suffix = f" ({'; '.join(details)})" if details else ""
                flash(
                    f"Imported {added} new prices from '{scraped['source']}'{suffix}.",
                    "success" if not details else "warning",
                )
            return redirect(url_for("market_page"))

        try:
            price = data_manager.add_market_price(request.form.to_dict())
            data_manager.log_activity(
                _current_user()["name"],
                f"Recorded {price.price_id}: {price.crop_code} @ ₹{price.price_per_quintal} ({price.market_name})",
                category="Market",
                status="Synced",
            )
            flash(f"Market price {price.price_id} recorded.", "success")
        except ValidationError as exc:
            flash(f"Validation failed: {exc}", "error")
        return redirect(url_for("market_page"))

    return _render_spa()


@app.route("/analysis")
@_require_login_page
def analysis_page():
    """Display NumPy & Pandas yield, weather correlation, and market spread analytics."""
    return _render_spa()


@app.route("/reports")
@app.route("/reports/<report_type>")
@_require_login_page
def reports_page(report_type: str = "all"):
    """Display crop-wise, season-wise, and market-wise reports with Matplotlib charts."""
    return _render_spa(include_charts=True)


@app.route("/download/<fmt>")
@_require_login_page
def download_format(fmt: str):
    """Download stored agricultural records in CSV, JSON, TXT, Pickle, or Struct Binary format."""
    fmt = fmt.lower()
    user = _current_user()
    if user.get("role") != "admin":
        # Never expose the shared ledger to a client. Client exports are built
        # from the same tenant-scoped snapshot used by that client's dashboard.
        state = _build_bootstrap_payload()
        if fmt == "json":
            content = json.dumps(state, ensure_ascii=False, indent=2).encode("utf-8")
            return send_file(
                io.BytesIO(content),
                mimetype="application/json",
                as_attachment=True,
                download_name="my_farm_records.json",
            )
        if fmt == "csv":
            tables = {
                "farmers": state.get("farmers", []),
                "lands": state.get("lands", []),
                "crops": state.get("crops", []),
                "cultivations": state.get("cultivations", []),
                "weather_soil": state.get("weather_soil", []),
                "market_prices": state.get("market_prices", []),
                "dispatches": state.get("dispatches", []),
            }
            requested = request.args.get("table", "")
            if requested:
                if requested not in tables:
                    return jsonify({"error": "Unsupported export table."}), 400
                tables = {requested: tables[requested]}
            mem = io.BytesIO()
            with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as archive:
                for name, rows in tables.items():
                    if name in config.CSV_SCHEMAS:
                        fields = config.CSV_SCHEMAS[name]
                    elif rows:
                        fields = list(rows[0])
                    else:
                        fields = ["order_id", "owner_id", "crop_code", "quantity_kg", "market_name", "status"]
                    text_buffer = io.StringIO(newline="")
                    writer = csv.DictWriter(text_buffer, fieldnames=fields, extrasaction="ignore")
                    writer.writeheader()
                    writer.writerows(rows)
                    archive.writestr(f"{name}.csv", text_buffer.getvalue())
            mem.seek(0)
            return send_file(
                mem,
                mimetype="application/zip",
                as_attachment=True,
                download_name="my_farm_records.zip",
            )
        return jsonify({"error": "This export is available to administrators only."}), 403

    data_manager.sync_all_formats()

    if fmt == "csv":
        table = request.args.get("table", "")
        if table in config.CSV_FILES:
            return send_file(config.CSV_FILES[table], as_attachment=True)
        mem = io.BytesIO()
        with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, path in config.CSV_FILES.items():
                if path.exists():
                    zf.write(path, arcname=f"{name}.csv")
        mem.seek(0)
        return send_file(
            mem,
            mimetype="application/zip",
            as_attachment=True,
            download_name="agri_csv_bundle.zip",
        )

    if fmt == "json":
        return send_file(config.JSON_DATA_FILE, as_attachment=True)
    if fmt == "txt":
        return send_file(config.TEXT_SUMMARY_FILE, as_attachment=True)
    if fmt == "pickle":
        return send_file(config.PICKLE_DATA_FILE, as_attachment=True)
    if fmt == "bin":
        return send_file(config.STRUCT_MARKET_FILE, as_attachment=True)

    return jsonify({"error": f"Unsupported format '{fmt}'."}), 400


@app.route("/api/summary")
def api_summary():
    """Public JSON health & summary endpoint for Render health checks."""
    return jsonify(
        {
            "kpis": analyze_crop_yields(data_manager.cultivations, data_manager.crops)[
                "kpis"
            ],
            "inventory": {
                "available_crop_count": len(data_manager.inventory.available_crop_codes),
                "active_market_count": len(data_manager.inventory.active_markets),
                "pending_dispatch_count": sum(
                    item.get("status") in {"Pending", "Approved"}
                    for item in data_manager.dispatch_orders
                ),
            },
            "counts": {
                "farmers": len(data_manager.farmers),
                "lands": len(data_manager.lands),
                "crops": len(data_manager.crops),
                "cultivations": len(data_manager.cultivations),
                "weather_soil": len(data_manager.weather_soil),
                "market_prices": len(data_manager.market_prices),
            },
        }
    )


# ---------------- Authentication Endpoints ----------------


@app.route("/api/auth/me")
def api_auth_me():
    return jsonify({"user": _current_user()})


@app.route("/api/auth/login", methods=["POST"])
def api_auth_login():
    payload = request.get_json(silent=True) or {}
    identifier = str(payload.get("identifier", "")).strip()
    password = str(payload.get("password", ""))

    user = data_manager.authenticate_user(identifier, password)
    if not user:
        return (
            jsonify({"ok": False, "error": "Invalid email/username or password."}),
            401,
        )

    session.clear()
    session["user"] = user
    session["auth_version"] = data_manager.auth_version(user["user_id"])
    if user["role"] == "client":
        data_manager.log_activity(
            f"{user['name']} ({user['user_id']})",
            "Signed into Client Dashboard",
            category="Auth",
            status="Active",
        )
        redirect_to = "/dashboard"
    else:
        redirect_to = "/admin"

    return jsonify(
        {
            "ok": True,
            "user": user,
            "redirect_to": redirect_to,
            "message": f"Welcome back, {user['name']}!",
            "state": _build_bootstrap_payload(
                include_charts=True, initial_path=redirect_to
            ),
        }
    )


def _send_password_reset_email(email: str, token: str) -> bool:
    """Send a reset link only when SMTP and a trusted public URL are configured."""
    host = os.getenv("SMTP_HOST", "").strip()
    base_url = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
    sender = os.getenv("SMTP_FROM", "").strip()
    if not host or not base_url or not sender:
        return False

    message = EmailMessage()
    message["Subject"] = "Reset your KisanKinetic password"
    message["From"] = sender
    message["To"] = email
    message.set_content(
        "We received a request to reset your KisanKinetic password. "
        "Use this one-time link within 30 minutes:\n\n"
        f"{base_url}/reset-password#token={token}\n\n"
        "If you did not request this, you can ignore this email."
    )

    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
        with smtplib.SMTP(host, port, timeout=10) as server:
            server.starttls()
            if username:
                server.login(username, password)
            server.send_message(message)
        return True
    except (OSError, smtplib.SMTPException, ValueError):
        app.logger.warning("Password reset email delivery failed")
        return False


@app.route("/api/auth/request-password-reset", methods=["POST"])
def api_request_password_reset():
    payload = request.get_json(silent=True) or {}
    email = str(payload.get("email", "")).strip()
    generic = "If an account exists for that email, a password reset link will be sent."
    if _allow_password_reset_request(request.remote_addr or "unknown"):
        issued = data_manager.create_password_reset_token(email)
        if issued:
            token, account_email = issued
            if not _send_password_reset_email(account_email, token):
                data_manager.clear_password_reset_token(account_email)
    return jsonify({"ok": True, "message": generic})


@app.route("/api/auth/reset-password", methods=["POST"])
def api_reset_password():
    payload = request.get_json(silent=True) or {}
    token = str(payload.get("token", ""))
    new_password = str(payload.get("password", ""))
    if len(new_password) < 12 or len(new_password) > 1024:
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Password must be between 12 and 1024 characters.",
                }
            ),
            400,
        )
    if not data_manager.reset_password(token, new_password):
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "This reset link is invalid or expired. Request a new one.",
                }
            ),
            400,
        )
    return jsonify(
        {
            "ok": True,
            "message": "Password reset complete. Sign in with your new password.",
        }
    )


def _allow_password_reset_request(client_ip: str) -> bool:
    """Limit reset emails to five per IP per hour without storing email addresses."""
    now = time.monotonic()
    cutoff = now - 3600
    with _reset_request_lock:
        for ip, timestamps in list(_reset_request_times.items()):
            recent = [stamp for stamp in timestamps if stamp > cutoff]
            if recent:
                _reset_request_times[ip] = recent
            else:
                _reset_request_times.pop(ip, None)
        attempts = _reset_request_times.setdefault(client_ip, [])
        if len(attempts) >= 5:
            return False
        attempts.append(now)
        return True


@app.route("/api/auth/register", methods=["POST"])
def api_auth_register():
    payload = request.get_json(silent=True) or {}
    try:
        user = data_manager.register_client_user(
            name=str(payload.get("name", "")),
            email=str(payload.get("email", "")),
            password=str(payload.get("password", "")),
            farmer_id=str(payload.get("farmer_id", "")),
        )
    except ValidationError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

    session.clear()
    session["user"] = user
    session["auth_version"] = data_manager.auth_version(user["user_id"])
    data_manager.log_activity(
        f"{user['name']} ({user['user_id']})",
        f"Created new client account ({user['email']})",
        category="Auth",
        status="Active",
    )
    return jsonify(
        {
            "ok": True,
            "user": user,
            "redirect_to": "/dashboard",
            "message": f"Account created for {user['name']}!",
            "state": _build_bootstrap_payload(
                include_charts=True, initial_path="/dashboard"
            ),
        }
    )


@app.route("/api/auth/logout", methods=["POST"])
def api_auth_logout():
    user = _current_user()
    if user and user.get("role") == "client":
        data_manager.log_activity(
            f"{user['name']} ({user['user_id']})",
            "Signed out of Client Dashboard",
            category="Auth",
            status="Synced",
        )
    session.pop("user", None)
    return jsonify(
        {
            "ok": True,
            "redirect_to": "/",
            "message": "Signed out safely.",
            "state": _build_public_payload(initial_path="/"),
        }
    )


# ---------------- Bootstrap & Protected CRUD APIs ----------------


@app.route("/api/bootstrap")
def api_bootstrap():
    """Role-aware bootstrap snapshot for React."""
    include_charts = request.args.get("charts", "0") == "1"
    return jsonify(_build_bootstrap_payload(include_charts=include_charts))


@app.route("/api/dispatch-updates")
@_require_login_api
def api_dispatch_updates():
    """Return only dispatches visible to the signed-in dashboard for live polling."""
    user = _current_user()
    if user.get("role") == "admin":
        dispatches = data_manager.dispatch_orders
    else:
        dispatches = [
            item
            for item in data_manager.dispatch_orders
            if item.get("owner_id") == user.get("user_id")
        ]
    response = jsonify({"dispatches": dispatches})
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/reports/charts/<chart_name>")
@_require_login_api
def api_private_report_chart(chart_name: str):
    """Serve a report image only from the signed-in account's private chart folder."""
    allowed_charts = {
        "crop_yield_chart.png",
        "season_production_chart.png",
        "market_price_chart.png",
    }
    if chart_name not in allowed_charts:
        return jsonify({"ok": False, "error": "Report chart not found."}), 404
    user = _current_user()
    private_key = hashlib.sha256(str(user["user_id"]).encode("utf-8")).hexdigest()
    chart_path = config.CHARTS_DIR / private_key / chart_name
    if not chart_path.is_file():
        _generate_user_charts(user)
    if not chart_path.is_file():
        return jsonify({"ok": False, "error": "Report chart not found."}), 404
    chart_bytes = chart_path.read_bytes()
    response = send_file(
        io.BytesIO(chart_bytes),
        mimetype="image/png",
        download_name=chart_name,
    )
    response.headers["Cache-Control"] = "private, no-store"
    return response


@app.route("/api/farmers", methods=["POST"])
@_require_login_api
def api_add_farmer():
    payload = request.get_json(silent=True) or {}
    user = _current_user()
    farmer_id = str(payload.get("farmer_id", "")).strip().upper()
    if (
        user["role"] == "client"
        and user.get("farmer_id")
        and not _client_owns_farmer(farmer_id)
    ):
        return jsonify({"ok": False, "error": "This account can only manage its linked farmer profile."}), 403
    try:
        farmer = data_manager.add_farmer(payload)
        if user["role"] == "client" and not user.get("farmer_id"):
            session["user"] = data_manager.link_user_to_farmer(user["user_id"], farmer.farmer_id)
        data_manager.log_activity(
            f"{farmer.name} ({farmer.farmer_id})",
            f"Registered farmer profile from {farmer.district}, {farmer.state}",
            category="Farmer",
            status="Synced",
        )
        return jsonify(
            {
                "ok": True,
                "message": f"Farmer {farmer.farmer_id} ({farmer.name}) saved across all 4 formats.",
                "state": _build_bootstrap_payload(),
            }
        )
    except ValidationError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/lands", methods=["POST"])
@_require_login_api
def api_add_land():
    payload = request.get_json(silent=True) or {}
    if not _client_owns_farmer(str(payload.get("farmer_id", ""))):
        return jsonify({"ok": False, "error": "This account can only manage its linked farmer profile."}), 403
    try:
        land = data_manager.add_land(payload)
        data_manager.log_activity(
            f"Farmer {land.farmer_id}",
            f"Mapped land parcel {land.land_id} ({land.area_hectares} ha, {land.soil_type})",
            category="Land",
            status="Synced",
        )
        return jsonify(
            {
                "ok": True,
                "message": f"Land parcel {land.land_id} linked to {land.farmer_id}.",
                "state": _build_bootstrap_payload(),
            }
        )
    except ValidationError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/crops", methods=["POST"])
@_require_admin_api
def api_add_crop():
    payload = request.get_json(silent=True) or {}
    try:
        crop = data_manager.add_crop(payload)
        data_manager.log_activity(
            _current_user()["name"],
            f"Added crop {crop.crop_code} ({crop.crop_name})",
            category="Crop",
            status="Synced",
        )
        return jsonify(
            {
                "ok": True,
                "message": f"Crop {crop.crop_code} ({crop.crop_name}) added.",
                "state": _build_bootstrap_payload(),
            }
        )
    except ValidationError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/cultivations", methods=["POST"])
@_require_login_api
def api_add_cultivation():
    payload = request.get_json(silent=True) or {}
    if not _client_owns_farmer(str(payload.get("farmer_id", ""))):
        return jsonify({"ok": False, "error": "This account can only manage its linked farmer profile."}), 403
    try:
        rec = data_manager.add_cultivation(payload)
        data_manager.log_activity(
            f"Farmer {rec.farmer_id}",
            f"Logged {rec.record_id}: {rec.yield_kg} kg {rec.crop_code}",
            category="Cultivation",
            status="Synced",
        )
        return jsonify(
            {
                "ok": True,
                "message": f"Cultivation {rec.record_id} recorded & added {rec.yield_kg} kg to inventory.",
                "state": _build_bootstrap_payload(),
            }
        )
    except ValidationError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/weather", methods=["POST"])
@_require_admin_api
def api_add_weather():
    payload = request.get_json(silent=True) or {}
    try:
        obs = data_manager.add_weather_soil(payload)
        data_manager.log_activity(
            f"Station {obs.district}",
            f"Recorded {obs.observation_id} (pH {obs.soil_ph}, {obs.rainfall_mm} mm)",
            category="Weather",
            status="Synced",
        )
        return jsonify(
            {
                "ok": True,
                "message": f"Observation {obs.observation_id} saved.",
                "state": _build_bootstrap_payload(),
            }
        )
    except ValidationError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/weather/refresh", methods=["POST"])
@_require_login_api
def api_refresh_weather():
    feed = fetch_live_weather(force_refresh=True)
    data_manager.log_activity(
        _current_user()["name"],
        f"Refreshed Open-Meteo telemetry ({feed['source']})",
        category="Weather",
        status="Active",
    )
    return jsonify(
        {
            "ok": True,
            "message": f"Weather feed refreshed from source: {feed['source']}.",
            "state": _build_bootstrap_payload(),
        }
    )


@app.route("/api/market-prices", methods=["POST"])
@_require_admin_api
def api_add_market_price():
    payload = request.get_json(silent=True) or {}
    try:
        price = data_manager.add_market_price(payload)
        data_manager.log_activity(
            _current_user()["name"],
            f"Recorded {price.price_id}: {price.crop_code} @ ₹{price.price_per_quintal} ({price.market_name})",
            category="Market",
            status="Synced",
        )
        return jsonify(
            {
                "ok": True,
                "message": f"Market price {price.price_id} recorded.",
                "state": _build_bootstrap_payload(),
            }
        )
    except ValidationError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/market-prices/scrape", methods=["POST"])
@_require_admin_api
def api_scrape_market_prices():
    payload = request.get_json(silent=True) or {}
    custom_url = str(payload.get("source_url", "")).strip() or None
    try:
        scraped = fetch_market_prices(source_url=custom_url, force_refresh=True)
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    added = 0
    for item in scraped["data"]:
        try:
            data_manager.add_market_price(item)
            added += 1
        except ValidationError:
            continue
    data_manager.log_activity(
        _current_user()["name"],
        f"Extracted {len(scraped['data'])} prices from {scraped['source']} ({added} new)",
        category="Market",
        status="Synced",
    )
    return jsonify(
        {
            "ok": True,
            "message": f"Extracted {len(scraped['data'])} prices from '{scraped['source']}' ({added} new added).",
            "state": _build_bootstrap_payload(),
        }
    )


@app.route("/api/inventory/dispatch", methods=["POST"])
@_require_login_api
def api_enqueue_dispatch():
    payload = request.get_json(silent=True) or {}
    try:
        owner = _current_user()
        order = data_manager.enqueue_dispatch(
            order_id=str(payload.get("order_id", "")),
            crop_code=str(payload.get("crop_code", "")),
            market_name=str(payload.get("market_name", "")),
            quantity_kg=float(payload.get("quantity_kg", 0)),
            owner=owner,
        )
        data_manager.log_activity(
            owner["name"],
            f"Booked dispatch {order.order_id}: {order.quantity_kg} kg {order.crop_code} -> {order.market_name}",
            category="Booking",
            status="Pending",
            metadata={"order_id": order.order_id, "owner_id": owner["user_id"]},
        )
        return jsonify(
            {
                "ok": True,
                "message": f"Queued dispatch {order.order_id} ({order.quantity_kg} kg -> {order.market_name}).",
                "state": _build_bootstrap_payload(),
            }
        )
    except (ValidationError, ValueError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/inventory/process-dispatch", methods=["POST"])
@_require_admin_api
def api_process_dispatch():
    try:
        processed = data_manager.process_next_dispatch()
        if not processed:
            return jsonify(
                {
                    "ok": True,
                    "message": "Dispatch FIFO queue is empty.",
                    "state": _build_bootstrap_payload(include_charts=True),
                }
            )
        data_manager.log_activity(
            "Admin Dispatch",
            f"Dispatched {processed.order_id}: {processed.quantity_kg} kg -> {processed.market_name}",
            category="Booking",
            status="Approved",
        )
        return jsonify(
            {
                "ok": True,
                "message": f"Dispatched {processed.order_id}: {processed.quantity_kg} kg to {processed.market_name}.",
                "state": _build_bootstrap_payload(include_charts=True),
            }
        )
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 409


@app.route("/api/inventory/undo", methods=["POST"])
@_require_admin_api
def api_undo_inventory():
    reverted = data_manager.inventory.undo_last_transaction()
    if not reverted:
        return jsonify(
            {
                "ok": True,
                "message": "Transaction stack is empty.",
                "state": _build_bootstrap_payload(include_charts=True),
            }
        )
    data_manager.log_activity(
        "Admin Inventory",
        f"Undo stack popped: {reverted['action']} {reverted['quantity_kg']} kg of {reverted['crop_code']}",
        category="Inventory",
        status="Synced",
    )
    return jsonify(
        {
            "ok": True,
            "message": f"Undo stack popped: {reverted['action']} {reverted['quantity_kg']} kg of {reverted['crop_code']}.",
            "state": _build_bootstrap_payload(include_charts=True),
        }
    )


@app.route("/api/admin/activity/<activity_id>/approve", methods=["POST"])
@_require_admin_api
def api_approve_activity(activity_id: str):
    item = data_manager.approve_activity(activity_id)
    if not item:
        return jsonify(
            {"ok": False, "error": f"Activity {activity_id} not found."}
        ), 404
    return jsonify(
        {
            "ok": True,
            "message": f"Approved {activity_id} ({item['actor']}).",
            "state": _build_bootstrap_payload(include_charts=True),
        }
    )


@app.route("/api/admin/users/<user_id>/link-farmer", methods=["POST"])
@_require_admin_api
def api_admin_link_farmer(user_id: str):
    payload = request.get_json(silent=True) or {}
    farmer_id = str(payload.get("farmer_id", "")).strip().upper()
    target = next((item for item in data_manager.users if item.get("user_id") == user_id), None)
    if not target or target.get("role") != "client":
        return jsonify({"ok": False, "error": "Client account not found."}), 404
    if not farmer_id or not any(item.farmer_id == farmer_id for item in data_manager.farmers):
        return jsonify({"ok": False, "error": "Choose an existing farmer profile."}), 400
    owner = next(
        (item for item in data_manager.users if item.get("farmer_id") == farmer_id and item.get("user_id") != user_id),
        None,
    )
    if owner:
        return jsonify({"ok": False, "error": "That farmer profile is already linked to another account."}), 409
    try:
        linked = data_manager.link_user_to_farmer(user_id, farmer_id)
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 409
    data_manager.log_activity(
        _current_user()["name"],
        f"Linked client {user_id} to farmer profile {farmer_id}",
        category="Account",
        status="Synced",
    )
    return jsonify({
        "ok": True,
        "message": f"Linked {target['name']} to {farmer_id}.",
        "user": linked,
        "state": _build_bootstrap_payload(include_charts=True),
    })


@app.route("/api/admin/sync", methods=["POST"])
@_require_admin_api
def api_admin_sync():
    data_manager.sync_all_formats()
    data_manager.log_activity(
        "Admin Console",
        "Triggered full 4-format storage sync (CSV, JSON, TXT, Pickle & Struct BIN)",
        category="Storage",
        status="Synced",
    )
    return jsonify(
        {
            "ok": True,
            "message": "Synchronized CSV, JSON, TXT, Pickle, and Struct Binary files.",
            "state": _build_bootstrap_payload(include_charts=True),
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
