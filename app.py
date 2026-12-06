"""Flask Web Application Entry Point (Render Start Command: gunicorn app:app)."""

import io
import os
import zipfile

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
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

data_manager = AgriDataManager()
if not config.STRUCT_MARKET_FILE.exists() or not config.PICKLE_DATA_FILE.exists():
    data_manager.sync_all_formats()


@app.route("/")
def index():
    """Overview dashboard showing KPIs, inventory structures, weather, and advisories."""
    yield_summary = analyze_crop_yields(data_manager.cultivations, data_manager.crops)
    market_summary = analyze_market_prices(data_manager.market_prices)
    weather_feed = fetch_live_weather(force_refresh=False)
    advisories = fetch_agri_advisories()
    return render_template(
        "index.html",
        kpis=yield_summary["kpis"],
        farmer_count=len(data_manager.farmers),
        land_count=len(data_manager.lands),
        crop_count=len(data_manager.crops),
        market_count=len(data_manager.inventory.active_markets),
        inventory=data_manager.inventory.snapshot(),
        recommendations=market_summary["recommendations"][:5],
        weather_feed=weather_feed,
        advisories=advisories["data"],
    )


@app.route("/farmers", methods=["GET", "POST"])
def farmers_page():
    """Manage farmer profiles and agricultural land parcels."""
    if request.method == "POST":
        action = request.form.get("action", "add_farmer")
        try:
            if action == "add_farmer":
                farmer = data_manager.add_farmer(request.form.to_dict())
                flash(
                    f"Farmer {farmer.farmer_id} ({farmer.name}) saved across all 4 formats.",
                    "success",
                )
            elif action == "add_land":
                land = data_manager.add_land(request.form.to_dict())
                flash(
                    f"Land parcel {land.land_id} linked to {land.farmer_id}.", "success"
                )
        except ValidationError as exc:
            flash(f"Validation failed: {exc}", "error")
        return redirect(url_for("farmers_page"))

    return render_template(
        "farmers.html",
        farmers=data_manager.farmers,
        lands=data_manager.lands,
    )


@app.route("/crops", methods=["GET", "POST"])
def crops_page():
    """Manage crop catalog, cultivation records, and inventory stack/queue."""
    if request.method == "POST":
        action = request.form.get("action", "")
        try:
            if action == "add_crop":
                crop = data_manager.add_crop(request.form.to_dict())
                flash(f"Crop {crop.crop_code} ({crop.crop_name}) added.", "success")
            elif action == "add_cultivation":
                rec = data_manager.add_cultivation(request.form.to_dict())
                flash(
                    f"Cultivation {rec.record_id} recorded & added {rec.yield_kg} kg to inventory.",
                    "success",
                )
            elif action == "undo_stock":
                reverted = data_manager.inventory.undo_last_transaction()
                if reverted:
                    flash(
                        f"Undo stack popped: {reverted['action']} {reverted['quantity_kg']} kg of {reverted['crop_code']}.",
                        "info",
                    )
                else:
                    flash("Transaction stack is empty.", "info")
            elif action == "enqueue_dispatch":
                order = data_manager.inventory.enqueue_dispatch(
                    order_id=request.form.get("order_id", ""),
                    crop_code=request.form.get("crop_code", ""),
                    market_name=request.form.get("market_name", ""),
                    quantity_kg=float(request.form.get("quantity_kg", 0)),
                )
                flash(
                    f"Queued dispatch {order.order_id} ({order.quantity_kg} kg -> {order.market_name}).",
                    "success",
                )
            elif action == "process_dispatch":
                processed = data_manager.inventory.process_next_dispatch()
                if processed:
                    flash(
                        f"Dispatched {processed.order_id}: {processed.quantity_kg} kg to {processed.market_name}.",
                        "success",
                    )
                else:
                    flash("Dispatch FIFO queue is empty.", "info")
        except (ValidationError, ValueError) as exc:
            flash(f"Action failed: {exc}", "error")
        return redirect(url_for("crops_page"))

    return render_template(
        "crops.html",
        crops=data_manager.crops,
        cultivations=data_manager.cultivations,
        farmers=data_manager.farmers,
        lands=data_manager.lands,
        inventory=data_manager.inventory.snapshot(),
    )


@app.route("/weather", methods=["GET", "POST"])
def weather_page():
    """Record rainfall, temperature, and soil NPK/pH telemetry plus live weather feed."""
    if request.method == "POST":
        action = request.form.get("action", "add_weather")
        if action == "refresh_live":
            feed = fetch_live_weather(force_refresh=True)
            flash(f"Weather feed refreshed from source: {feed['source']}.", "info")
            return redirect(url_for("weather_page"))
        try:
            obs = data_manager.add_weather_soil(request.form.to_dict())
            flash(f"Observation {obs.observation_id} saved.", "success")
        except ValidationError as exc:
            flash(f"Validation failed: {exc}", "error")
        return redirect(url_for("weather_page"))

    weather_feed = fetch_live_weather(force_refresh=False)
    weather_stats = analyze_weather_and_soil(data_manager.weather_soil)
    return render_template(
        "weather.html",
        records=data_manager.weather_soil,
        weather_feed=weather_feed,
        weather_stats=weather_stats,
    )


@app.route("/market-prices", methods=["GET", "POST"])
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
            flash(f"Market price {price.price_id} recorded.", "success")
        except ValidationError as exc:
            flash(f"Validation failed: {exc}", "error")
        return redirect(url_for("market_page"))

    market_analysis = analyze_market_prices(data_manager.market_prices)
    return render_template(
        "market.html",
        prices=data_manager.market_prices,
        crops=data_manager.crops,
        recommendations=market_analysis["recommendations"],
    )


@app.route("/analysis")
def analysis_page():
    """Display NumPy & Pandas yield, weather correlation, and market spread analytics."""
    yield_data = analyze_crop_yields(data_manager.cultivations, data_manager.crops)
    weather_data = analyze_weather_and_soil(data_manager.weather_soil)
    correlation = correlate_weather_with_yield(
        data_manager.cultivations, data_manager.weather_soil
    )
    market_data = analyze_market_prices(data_manager.market_prices)
    return render_template(
        "analysis.html",
        yield_data=yield_data,
        weather_data=weather_data,
        correlation=correlation,
        market_data=market_data,
    )


@app.route("/reports")
@app.route("/reports/<report_type>")
def reports_page(report_type: str = "all"):
    """Display crop-wise, season-wise, and market-wise reports with Matplotlib charts."""
    charts = generate_matplotlib_charts(data_manager)
    crop_report = build_crop_wise_report(data_manager)
    season_report = build_season_wise_report(data_manager)
    market_report = build_market_wise_report(data_manager)
    binary_preview = data_manager.read_binary_market_preview()[:6]
    return render_template(
        "reports.html",
        active_tab=report_type,
        charts=charts,
        crop_report=crop_report,
        season_report=season_report,
        market_report=market_report,
        binary_preview=binary_preview,
    )


@app.route("/download/<fmt>")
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

    return jsonify({"error": f"Unsupported format '{fmt}'."}), 400


@app.route("/api/summary")
def api_summary():
    """JSON API summary endpoint for programmatic verification."""
    return jsonify(
        {
            "kpis": analyze_crop_yields(data_manager.cultivations, data_manager.crops)[
                "kpis"
            ],
            "inventory": data_manager.inventory.snapshot(),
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


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
