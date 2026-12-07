"""Flask Web Application Entry Point (Render Start Command: gunicorn app:app)."""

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
    assess_soil_npk,
    correlate_weather_with_yield,
    recommend_crops_for_districts,
)
from reports import (
    build_crop_wise_report,
    build_intelligence_report,
    build_market_wise_report,
    build_season_wise_report,
    chart_filenames,
    generate_matplotlib_charts,
)
from scraper import (
    build_dynamic_advisories,
    fetch_agri_advisories,
    fetch_live_weather,
    fetch_market_prices,
)
from storage import AgriDataManager
from validators import ValidationError

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.secret_key = os.environ.get("SECRET_KEY", "smart-agri-group6-dev-key")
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
            return (
                jsonify(
                    {
                        "error": "Forbidden: Admin privileges required.",
                        "redirect": "/dashboard",
                    }
                ),
                403,
            )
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
    return bool(
        user
        and (
            user.get("role") == "admin"
            or (user.get("farmer_id") and user.get("farmer_id") == farmer_id.strip().upper())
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
    }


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
        data_manager.cultivations, data_manager.weather_soil, farmers=data_manager.farmers
    )
    market_summary = analyze_market_prices(
        data_manager.market_prices, stock_by_crop=data_manager.inventory.stock_by_crop
    )
    weather_feed = fetch_live_weather(force_refresh=False)
    advisories = fetch_agri_advisories()
    advisor = recommend_crops_for_districts(
        data_manager.crops,
        data_manager.weather_soil,
        data_manager.market_prices,
        data_manager.cultivations,
    )
    charts = (
        generate_matplotlib_charts(data_manager, scope="admin")
        if include_charts
        else chart_filenames("admin")
    )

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
        "advisories": build_dynamic_advisories(
            advisories["data"],
            weather_feed=weather_feed,
            weather_analysis=weather_stats,
            crop_recommendations=advisor["recommendations"],
        ),
        "analytics": {
            "yield_data": yield_summary,
            "weather_data": weather_stats,
            "correlation": correlation,
            "market_data": market_summary,
            "soil_health": advisor["soil_health"],
            "crop_recommendations": advisor["recommendations"][:12],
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
        farmer_id = user.get("farmer_id", "")
        own_farmers = [item for item in data_manager.farmers if item.farmer_id == farmer_id]
        own_lands = [item for item in data_manager.lands if item.farmer_id == farmer_id]
        own_cultivations = [
            item for item in data_manager.cultivations if item.farmer_id == farmer_id
        ]
        own_districts = {item.district.casefold() for item in own_farmers}
        own_weather = [
            item
            for item in data_manager.weather_soil
            if item.district.casefold() in own_districts
        ]
        own_yield_summary = analyze_crop_yields(own_cultivations, data_manager.crops)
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
            farmers=own_farmers,
            cultivations=own_cultivations,
            crops=data_manager.crops,
            weather_soil=own_weather,
            market_prices=data_manager.market_prices,
            inventory=own_inventory,
        )
        own_weather_stats = analyze_weather_and_soil(own_weather)
        own_market_summary = analyze_market_prices(
            data_manager.market_prices, stock_by_crop=own_inventory.stock_by_crop
        )
        own_advisor = recommend_crops_for_districts(
            data_manager.crops,
            own_weather,
            data_manager.market_prices,
            own_cultivations,
        )
        client_scope = f"client_{farmer_id or user['user_id']}"
        payload["farmers"] = [item.to_dict() for item in own_farmers]
        payload["lands"] = [item.to_dict() for item in own_lands]
        payload["cultivations"] = [
            {**item.to_dict(), "yield_per_hectare_kg": item.yield_per_hectare_kg}
            for item in own_cultivations
        ]
        payload["weather_soil"] = [item.to_dict() for item in own_weather]
        payload["kpis"] = own_yield_summary["kpis"]
        payload["recommendations"] = own_market_summary["recommendations"]
        payload["advisories"] = build_dynamic_advisories(
            advisories["data"],
            weather_feed=weather_feed,
            weather_analysis=own_weather_stats,
            crop_recommendations=own_advisor["recommendations"],
        )
        payload["analytics"]["yield_data"] = own_yield_summary
        payload["analytics"]["weather_data"] = own_weather_stats
        payload["analytics"]["market_data"] = own_market_summary
        payload["analytics"]["correlation"] = correlate_weather_with_yield(
            own_cultivations, own_weather, farmers=own_farmers
        )
        payload["analytics"]["soil_health"] = own_advisor["soil_health"]
        payload["analytics"]["crop_recommendations"] = own_advisor["recommendations"][:12]
        payload["reports"]["crop_report"] = build_crop_wise_report(own_report_manager)
        payload["reports"]["season_report"] = build_season_wise_report(own_report_manager)
        payload["reports"]["charts"] = (
            generate_matplotlib_charts(own_report_manager, scope=client_scope)
            if include_charts
            else chart_filenames(client_scope)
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
                owner = _current_user()
                order = data_manager.enqueue_dispatch(
                    order_id=request.form.get("order_id", ""),
                    crop_code=request.form.get("crop_code", ""),
                    market_name=request.form.get("market_name", ""),
                    quantity_kg=float(request.form.get("quantity_kg", 0)),
                    owner=owner,
                )
                data_manager.log_activity(
                    owner["name"],
                    f"Booked {order.order_id}: {order.quantity_kg} kg {order.crop_code} -> {order.market_name}",
                    category="Booking",
                    status="Pending",
                    metadata={"order_id": order.order_id, "owner_id": owner["user_id"]},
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
    data_manager.sync_all_formats()
    fmt = fmt.lower()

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
    if fmt == "intelligence":
        scope_dm = _scoped_data_manager(_current_user())
        report = build_intelligence_report(scope_dm)
        mem = io.BytesIO(json.dumps(report, indent=2, ensure_ascii=False).encode("utf-8"))
        mem.seek(0)
        return send_file(
            mem,
            mimetype="application/json",
            as_attachment=True,
            download_name="agri_intelligence_report.json",
        )

    return jsonify({"error": f"Unsupported format '{fmt}'."}), 400


def _scoped_data_manager(user: dict | None):
    """Return full data_manager for admins or a tenant-filtered namespace for clients."""
    if not user or user.get("role") == "admin":
        return data_manager
    farmer_id = user.get("farmer_id", "")
    own_farmers = [item for item in data_manager.farmers if item.farmer_id == farmer_id]
    own_cultivations = [item for item in data_manager.cultivations if item.farmer_id == farmer_id]
    own_districts = {item.district.casefold() for item in own_farmers}
    own_weather = [
        item for item in data_manager.weather_soil if item.district.casefold() in own_districts
    ]
    own_stock = {
        code: max(
            0.0,
            sum(float(c.yield_kg) for c in own_cultivations if c.crop_code == code)
            - sum(
                float(o.get("quantity_kg", 0))
                for o in data_manager.dispatch_orders
                if o.get("owner_id") == user["user_id"]
                and o.get("status") in {"Pending", "Approved", "Dispatched"}
                and o.get("crop_code") == code
            ),
        )
        for code in {c.crop_code for c in own_cultivations}
    }
    return SimpleNamespace(
        farmers=own_farmers,
        crops=data_manager.crops,
        cultivations=own_cultivations,
        weather_soil=own_weather,
        market_prices=data_manager.market_prices,
        inventory=SimpleNamespace(stock_by_crop=own_stock),
    )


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
        include_charts = False
    else:
        redirect_to = "/admin"
        include_charts = True

    return jsonify(
        {
            "ok": True,
            "user": user,
            "redirect_to": redirect_to,
            "message": f"Welcome back, {user['name']}!",
            "state": _build_bootstrap_payload(
                include_charts=include_charts, initial_path=redirect_to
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
            "state": _build_bootstrap_payload(initial_path="/dashboard"),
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


@app.route("/api/farmers/<farmer_id>", methods=["PUT", "PATCH"])
@_require_login_api
def api_update_farmer(farmer_id: str):
    """Update a farmer profile (owner client or admin)."""
    if not _client_owns_farmer(farmer_id):
        return jsonify({"ok": False, "error": "This account can only manage its linked farmer profile."}), 403
    payload = request.get_json(silent=True) or {}
    try:
        farmer = data_manager.update_farmer(farmer_id, payload)
        data_manager.log_activity(
            f"{farmer.name} ({farmer.farmer_id})",
            f"Updated farmer profile ({farmer.district}, {farmer.state})",
            category="Farmer",
            status="Synced",
        )
        return jsonify(
            {
                "ok": True,
                "message": f"Farmer {farmer.farmer_id} updated across all 4 formats.",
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
@_require_login_api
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
@_require_login_api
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
@_require_login_api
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
@_require_login_api
def api_scrape_market_prices():
    payload = request.get_json(silent=True) or {}
    custom_url = str(payload.get("source_url", "")).strip() or None
    try:
        scraped = fetch_market_prices(source_url=custom_url, force_refresh=True)
    except Exception:
        app.logger.exception("API market price scrape failed")
        return jsonify({"ok": False, "error": "Market price extraction failed unexpectedly."}), 500

    counts = data_manager.upsert_scraped_market_prices(scraped["data"])
    added = counts["added"]
    updated = counts["updated"]
    data_manager.log_activity(
        _current_user()["name"],
        f"Extracted {len(scraped['data'])} prices from {scraped['source']} ({added} new, {updated} updated)",
        category="Market",
        status="Synced" if (added or updated) else "Active",
    )
    if scraped.get("fallback"):
        msg = (
            f"{scraped.get('message', 'Custom URL unavailable.')} "
            f"Imported {added} new and updated {updated} sample-feed records instead."
        )
    else:
        msg = (
            f"Extracted {len(scraped['data'])} prices from '{scraped['source']}' "
            f"({added} new, {updated} updated)."
        )
    return jsonify(
        {
            "ok": True,
            "message": msg,
            "fallback": bool(scraped.get("fallback")),
            "counts": counts,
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


@app.route("/api/inventory/dispatch/<order_id>/cancel", methods=["POST"])
@_require_login_api
def api_cancel_dispatch(order_id: str):
    """Allow owner client (or admin) to cancel a pending dispatch order and release stock."""
    owner = _current_user()
    try:
        cancelled = data_manager.cancel_dispatch(order_id, owner)
        data_manager.log_activity(
            owner["name"],
            f"Cancelled dispatch {cancelled['order_id']} ({cancelled['quantity_kg']} kg {cancelled['crop_code']})",
            category="Booking",
            status="Cancelled",
        )
        return jsonify(
            {
                "ok": True,
                "message": f"Cancelled dispatch {cancelled['order_id']}.",
                "state": _build_bootstrap_payload(),
            }
        )
    except PermissionError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 403
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/inventory/undo", methods=["POST"])
@_require_admin_api
def api_undo_inventory():
    reverted = data_manager.undo_last_transaction()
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


@app.route("/api/admin/activity/<activity_id>/reject", methods=["POST"])
@_require_admin_api
def api_reject_activity(activity_id: str):
    payload = request.get_json(silent=True) or {}
    reason = str(payload.get("reason", ""))
    item = data_manager.reject_activity(activity_id, reason=reason)
    if not item:
        return jsonify(
            {"ok": False, "error": f"Pending activity {activity_id} not found."}
        ), 404
    return jsonify(
        {
            "ok": True,
            "message": f"Rejected {activity_id} ({item['actor']}).",
            "state": _build_bootstrap_payload(include_charts=True),
        }
    )


# ---------------- Smart Agriculture Intelligence Endpoints ----------------


@app.route("/api/intelligence/crop-advisor")
@_require_login_api
def api_intelligence_crop_advisor():
    """Return soil NPK fertility diagnostics and crop suitability scores."""
    scope_dm = _scoped_data_manager(_current_user())
    season = request.args.get("season", "").strip() or None
    result = recommend_crops_for_districts(
        scope_dm.crops,
        scope_dm.weather_soil,
        scope_dm.market_prices,
        scope_dm.cultivations,
        target_season=season,
    )
    return jsonify({"ok": True, **result})


@app.route("/api/intelligence/arbitrage")
@_require_login_api
def api_intelligence_arbitrage():
    """Return inter-mandi arbitrage opportunities and sell/hold signals."""
    scope_dm = _scoped_data_manager(_current_user())
    market_data = analyze_market_prices(
        scope_dm.market_prices, stock_by_crop=scope_dm.inventory.stock_by_crop
    )
    return jsonify(
        {
            "ok": True,
            "arbitrage": market_data["arbitrage"],
            "signals": market_data["recommendations"],
        }
    )


@app.route("/api/intelligence/weather-risk")
@_require_login_api
def api_intelligence_weather_risk():
    """Return live weather telemetry, 3-day outlook, and agrometeorological risk alerts."""
    feed = fetch_live_weather(force_refresh=False)
    scope_dm = _scoped_data_manager(_current_user())
    return jsonify(
        {
            "ok": True,
            "source": feed.get("source"),
            "alerts": feed.get("alerts", []),
            "hubs": feed.get("data", []),
            "soil_health": assess_soil_npk(scope_dm.weather_soil),
        }
    )


@app.route("/api/intelligence/summary")
@_require_login_api
def api_intelligence_summary():
    """Return unified executive agronomic & market intelligence snapshot."""
    scope_dm = _scoped_data_manager(_current_user())
    return jsonify({"ok": True, **build_intelligence_report(scope_dm)})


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
