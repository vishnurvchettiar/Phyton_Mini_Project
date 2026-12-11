import React, { useEffect, useMemo, useState } from "react";
import { postJson } from "../api.js";
import { useAccessibleFieldLabels } from "../hooks/useAccessibleFieldLabels.js";
import ReportChart from "./ReportChart.jsx";

export default function ClientPortal({
  data,
  dispatchSyncStatus = "connecting",
  route,
  navigate,
  onStateUpdate,
  notify,
  onOpenAdvisory,
  onLogout,
}) {
  useAccessibleFieldLabels();
  const [folderTab, setFolderTab] = useState(0);
  const [seasonFilter, setSeasonFilter] = useState("All");
  const [search, setSearch] = useState("");
  const [calcCode, setCalcCode] = useState("ONIN-105");
  const [calcKg, setCalcKg] = useState(3000);
  const [reportTab, setReportTab] = useState("all");
  const [busy, setBusy] = useState(false);
  const isAdmin = data.user?.role === "admin";

  // Forms state
  const [farmerForm, setFarmerForm] = useState({
    farmer_id: "",
    name: "",
    phone: "",
    email: "",
    village: "",
    district: "",
    state: "",
  });
  const [landForm, setLandForm] = useState({
    land_id: "",
    farmer_id: data.farmers?.[0]?.farmer_id || "",
    area_hectares: "",
    soil_type: "",
    irrigation_type: "",
    location: "",
  });
  const [cropForm, setCropForm] = useState({
    crop_code: "",
    crop_name: "",
    category: "",
    season: "Kharif",
    duration_days: "110",
    ideal_temp_c: "27.5",
  });
  const [culForm, setCulForm] = useState({
    record_id: "",
    farmer_id: data.farmers?.[0]?.farmer_id || "",
    land_id: data.lands?.[0]?.land_id || "",
    crop_code: data.crops?.[0]?.crop_code || "RIC-101",
    season: "Kharif",
    year: "2026",
    sowing_date: "",
    harvest_date: "",
    area_planted_ha: "",
    yield_kg: "",
  });
  const [dispatchForm, setDispatchForm] = useState({
    order_id: "",
    crop_code: data.inventory?.available_crop_codes?.[0] || "RIC-101",
    market_name: "Lasalgaon APMC",
    quantity_kg: "250",
  });
  const [weatherForm, setWeatherForm] = useState({
    observation_id: "",
    district: "",
    season: "Kharif",
    date: "",
    rainfall_mm: "",
    temperature_c: "",
    humidity_pct: "",
    soil_ph: "6.8",
    nitrogen_kg_ha: "240",
    phosphorus_kg_ha: "42",
    potassium_kg_ha: "185",
  });
  const [priceForm, setPriceForm] = useState({
    price_id: "",
    crop_code: data.crops?.[0]?.crop_code || "RIC-101",
    crop_name: data.crops?.[0]?.crop_name || "Paddy (Rice)",
    market_name: "",
    state: "",
    price_per_quintal: "",
    arrivals_tonnes: "",
    recorded_date: "",
  });
  const [scrapeUrl, setScrapeUrl] = useState("");

  useEffect(() => {
    const farmerIds = new Set((data.farmers || []).map((farmer) => farmer.farmer_id));
    const landIds = new Set((data.lands || []).map((land) => land.land_id));
    const defaultFarmerId = data.farmers?.[0]?.farmer_id || "";
    const defaultLandId = data.lands?.[0]?.land_id || "";

    setLandForm((form) => ({
      ...form,
      farmer_id: farmerIds.has(form.farmer_id) ? form.farmer_id : defaultFarmerId,
    }));
    setCulForm((form) => ({
      ...form,
      farmer_id: farmerIds.has(form.farmer_id) ? form.farmer_id : defaultFarmerId,
      land_id: landIds.has(form.land_id) ? form.land_id : defaultLandId,
    }));
  }, [data.farmers, data.lands]);

  const cropSeasonMap = useMemo(() => {
    const map = {};
    (data.crops || []).forEach((c) => {
      map[c.crop_code] = c.season;
    });
    return map;
  }, [data.crops]);

  const filteredRecs = useMemo(() => {
    return (data.recommendations || []).filter((r) => {
      const s = cropSeasonMap[r.crop_code] || "Kharif";
      const okSeason = seasonFilter === "All" || s === seasonFilter;
      const q = search.trim().toLowerCase();
      const okQuery =
        !q ||
        `${r.crop_code} ${r.crop_name} ${r.best_market} ${r.state}`
          .toLowerCase()
          .includes(q);
      return okSeason && okQuery;
    });
  }, [data.recommendations, cropSeasonMap, seasonFilter, search]);

  const selectedCalcRec =
    (data.recommendations || []).find((r) => r.crop_code === calcCode) ||
    data.recommendations?.[0];
  const estPayout = selectedCalcRec
    ? Math.round((calcKg / 100) * Number(selectedCalcRec.best_price_per_quintal || 0))
    : 0;

  async function runAction(fn, resetFn) {
    setBusy(true);
    try {
      const res = await fn();
      if (res.state) onStateUpdate(res.state);
      notify(res.message || "Saved successfully.", "ok");
      if (resetFn) resetFn();
    } catch (err) {
      notify(err.message || "Action failed.", "err");
    } finally {
      setBusy(false);
    }
  }

  const navItems = [
    { path: "/dashboard", label: "Dashboard" },
    { path: "/market-prices", label: "Mandi Rates" },
    { path: "/farmers", label: "Farmers & Land" },
    { path: "/crops", label: "Crops & Stock" },
    { path: "/weather", label: "Weather & Soil" },
    { path: "/analysis", label: "Analytics" },
    { path: "/reports", label: "Reports" },
  ];

  const folderTabs = [
    "01 · Mandi Rates",
    "02 · Crop Stock & Estimator",
    "03 · Weather & Soil",
    "04 · Advisories",
  ];

  return (
    <div className={route === "/dashboard" ? "client-portal-home" : ""}>
      {/* Brandemic-Inspired Top Navigation (Client Workspace Only) */}
      <header className="kk-header">
        <div className="kk-header-inner">
          <div className="kk-brand" onClick={() => navigate("/dashboard")}>
            <span className="kk-logo">KK</span>
            <div>
              <div style={{ fontWeight: 800, fontSize: "0.95rem" }}>KisanKinetic</div>
              <div style={{ fontSize: "0.72rem", color: "var(--emerald)" }}>
                Client · {data.user?.name}
              </div>
            </div>
          </div>

          <nav className="kk-nav" aria-label="Client Navigation">
            {navItems.map((item) => (
              <button
                key={item.path}
                type="button"
                className={`kk-nav-btn ${route === item.path ? "is-active" : ""}`}
                onClick={() => navigate(item.path)}
              >
                {item.label}
              </button>
            ))}
          </nav>

          <div style={{ display: "flex", gap: "0.55rem", flexWrap: "wrap" }}>
            <span className={`tag ${dispatchSyncStatus === "connected" ? "tag-emerald" : "tag-amber"}`} role="status" aria-live="polite">
              {dispatchSyncStatus === "connected" ? "Dispatch updates connected" : "Reconnecting to dispatch updates…"}
            </span>
            {data.user?.role === "admin" && (
              <button
                type="button"
                className="btn-shine btn-emerald"
                onClick={() => navigate("/admin")}
              >
                ← Back to Admin
              </button>
            )}
            <button
              type="button"
              className="btn-shine btn-violet"
              onClick={() => {
                navigate("/dashboard");
                setFolderTab(1);
              }}
            >
              Book Dispatch
            </button>
            <button
              type="button"
              className="btn-shine btn-ghost"
              onClick={() => navigate("/")}
            >
              Public Site
            </button>
            <button
              type="button"
              className="btn-shine btn-ghost"
              onClick={onLogout}
            >
              Sign Out
            </button>
          </div>
        </div>
      </header>

      <main className="kk-main">
        {/* CLIENT DASHBOARD OVERVIEW */}
        {route === "/dashboard" && (
          <div className="anim-rise overview-page">
            <section className="overview-hero">
              <div className="overview-hero-copy">
                <div className="overview-eyebrow"><span className="beacon-dot" /> FIELD BRIEFING <span className="overview-eyebrow-divider">/</span> FARM OPERATIONS</div>
                <h1>Good decisions<br />start <em>in the field.</em></h1>
                <p>Harvest performance, local weather and the strongest mandi rates, together in one clear view.</p>
                <div className="overview-hero-actions">
                  <button type="button" className="btn-shine btn-forest" onClick={() => navigate("/market-prices")}>Explore mandi rates <span aria-hidden="true">↗</span></button>
                  <button type="button" className="overview-text-link" onClick={() => navigate("/crops")}>Manage crop stock <span aria-hidden="true">→</span></button>
                </div>
                <div className="overview-live-note"><span className="beacon-dot" />
                  {data.weather_feed?.source === "fallback-sample"
                    ? "Sample weather · live feed unavailable"
                    : `${data.weather_feed?.source || "Weather feed"}${data.weather_feed?.cached_at ? ` · updated ${new Date(data.weather_feed.cached_at).toLocaleString()}` : ""}`}
                </div>
              </div>
              <aside className="field-weather-card" aria-label="Current field weather">
                <div className="field-weather-top"><span>FIELD CONDITIONS</span><span className="weather-sun" aria-hidden="true">☀</span></div>
                <div className="field-weather-place">{data.weather_feed?.data?.[0]?.district || "Local fields"}<span>{data.weather_feed?.data?.[0]?.state || "India"}</span></div>
                <div className="field-weather-temp">{data.weather_feed?.data?.[0]?.temperature_c ?? "—"}<span>°C</span></div>
                <div className="field-weather-desc">Today’s growing conditions</div>
                <div className="field-weather-details">
                  <div><span>Humidity</span><strong>{data.weather_feed?.data?.[0]?.humidity_pct ?? "—"}%</strong></div>
                  <div><span>Rainfall</span><strong>{data.weather_feed?.data?.[0]?.rainfall_mm ?? "—"} mm</strong></div>
                </div>
                <button type="button" className="field-weather-link" onClick={() => { setFolderTab(2); document.querySelector(".folder-section")?.scrollIntoView({ behavior: "smooth", block: "start" }); }}>View field outlook <span aria-hidden="true">↗</span></button>
                <div className="weather-orbit weather-orbit-one" aria-hidden="true" /><div className="weather-orbit weather-orbit-two" aria-hidden="true" />
              </aside>
              <div className="overview-hero-mark" aria-hidden="true"><span>✳</span></div>
            </section>

            <section className="overview-metrics" aria-label="Agriculture overview metrics">
              <div className="overview-metric"><span className="metric-index">01</span><div><span className="metric-label">My farm</span><strong>{data.farmers?.length ?? 0}</strong><small>{data.lands?.length ?? 0} mapped land parcels</small></div><span className="metric-symbol" aria-hidden="true">♧</span></div>
              <div className="overview-metric"><span className="metric-index">02</span><div><span className="metric-label">My harvest</span><strong>{Number(data.kpis?.total_production_kg || 0).toLocaleString()} <small>kg</small></strong><small>{data.kpis?.total_records ?? 0} verified harvests</small></div><span className="metric-symbol" aria-hidden="true">↗</span></div>
              <div className="overview-metric"><span className="metric-index">03</span><div><span className="metric-label">Average yield</span><strong>{data.kpis?.mean_yield_per_ha ?? 0} <small>kg/ha</small></strong><small>Leading crop · {data.kpis?.top_crop || "—"}</small></div><span className="metric-symbol" aria-hidden="true">⌁</span></div>
              <div className="overview-metric"><span className="metric-index">04</span><div><span className="metric-label">Dispatch requests</span><strong>{data.counts?.pending_dispatches ?? 0}</strong><small>Awaiting warehouse review</small></div><span className="metric-symbol" aria-hidden="true">◎</span></div>
            </section>

            {!data.farmers?.length && (
              <section className="dark-card" aria-labelledby="farm-setup-title" style={{ marginTop: "1rem" }}>
                <h2 id="farm-setup-title" style={{ margin: "0 0 0.4rem" }}>Set up your farm workspace</h2>
                <p style={{ margin: "0 0 1rem", color: "var(--ink-muted)", lineHeight: 1.6 }}>
                  This account is not linked to a farmer profile yet. Add your own profile to see your land, harvest, and yield here. Farm records are private to each account.
                </p>
                <button type="button" className="btn-shine btn-emerald" onClick={() => navigate("/farmers")}>
                  Add my farmer profile →
                </button>
              </section>
            )}
            {!!data.farmers?.length && !data.cultivations?.length && (
              <section className="dark-card" aria-labelledby="harvest-setup-title" style={{ marginTop: "1rem" }}>
                <h2 id="harvest-setup-title" style={{ margin: "0 0 0.4rem" }}>Your farm is linked</h2>
                <p style={{ margin: "0 0 1rem", color: "var(--ink-muted)", lineHeight: 1.6 }}>
                  No harvest records are linked to this profile yet. Add your land first, then log a cultivation to calculate production and average yield.
                </p>
                <button type="button" className="btn-shine btn-emerald" onClick={() => navigate(data.lands?.length ? "/crops" : "/farmers")}>
                  {data.lands?.length ? "Log a harvest →" : "Map my land →"}
                </button>
              </section>
            )}

            {/* Two-Row Edge-Faded Mandi Marquee */}
            <section className="marquee-wrap" aria-label="Saved Mandi Rates">
              <div className="marquee-track">
                {[...(data.recommendations || []), ...(data.recommendations || []), ...(data.recommendations || [])].map(
                  (rec, idx) => (
                    <div key={`${rec.crop_code}-${idx}`} className="marquee-chip">
                      <span style={{ color: "var(--emerald)", fontWeight: 800 }}>
                        {rec.crop_name}
                      </span>
                      <span style={{ color: "var(--ink-muted)" }}>{rec.best_market}</span>
                      <span style={{ color: "var(--amber)", fontWeight: 800 }}>
                        ₹{rec.best_price_per_quintal}/qtl
                      </span>
                    </div>
                  )
                )}
              </div>
            </section>

            {/* Brandemic Stacked Paper Folders (#f2efe9) */}
            <section className="folder-section paper-scope">
              <div className="folder-tabs" role="tablist">
                {folderTabs.map((label, idx) => (
                  <button
                    key={label}
                    type="button"
                    role="tab"
                    aria-selected={folderTab === idx}
                    className={`folder-tab ${folderTab === idx ? "is-active" : ""}`}
                    onClick={() => setFolderTab(idx)}
                  >
                    {label}
                  </button>
                ))}
              </div>

              <div className="folder-body">
                {folderTab === 0 && (
                  <div className="anim-rise">
                    <div
                      style={{
                        display: "flex",
                        flexWrap: "wrap",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: "0.9rem",
                        marginBottom: "1.1rem",
                      }}
                    >
                      <div>
                        <h2 style={{ margin: 0, fontSize: "1.45rem" }}>
                          Highest Recorded Mandi Rates
                        </h2>
                        <p style={{ margin: "0.2rem 0 0", color: "var(--ink-dark-muted)", fontSize: "0.86rem" }}>
                          Compare saved rates by season. Each rate includes its recorded date and source.
                        </p>
                      </div>
                      <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                        {["All", "Kharif", "Rabi", "Zaid"].map((s) => (
                          <button
                            key={s}
                            type="button"
                            onClick={() => setSeasonFilter(s)}
                            className="btn-shine"
                            style={{
                              padding: "0.42rem 0.9rem",
                              fontSize: "0.78rem",
                              background: seasonFilter === s ? "var(--ink-dark)" : "#fff",
                              color: seasonFilter === s ? "#fff" : "var(--ink-dark)",
                              borderColor: "var(--border-light)",
                            }}
                          >
                            {s}
                          </button>
                        ))}
                        {isAdmin && <button
                          type="button"
                          disabled={busy}
                          className="btn-shine btn-violet"
                          style={{ padding: "0.42rem 0.95rem", fontSize: "0.78rem" }}
                          onClick={() =>
                            runAction(() => postJson("/api/market-prices/scrape", {}))
                          }
                        >
                        {busy ? "Refreshing market feed…" : "Sync BS4 Feed"}
                        </button>}
                      </div>
                    </div>

                    <div className="field" style={{ maxWidth: 340, marginBottom: "1rem" }}>
                      <input
                        type="search"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder="Search crop, mandi, or state..."
                      />
                    </div>

                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "0.85rem" }}>
                      {filteredRecs.map((rec, i) => (
                        <div key={rec.crop_code} className="paper-card">
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                            <span className="tag tag-violet">{rec.crop_code}</span>
                            <span style={{ fontSize: "0.75rem", color: "var(--ink-dark-muted)" }}>
                              0{i + 1}
                            </span>
                          </div>
                          <div style={{ fontWeight: 800, fontSize: "1.02rem", marginTop: "0.55rem" }}>
                            {rec.crop_name}
                          </div>
                          <div style={{ fontSize: "0.82rem", color: "var(--ink-dark-muted)", marginTop: "0.15rem" }}>
                            {rec.best_market} · {rec.state}
                          </div>
                          <div style={{ marginTop: "0.75rem", fontSize: "1.35rem", fontWeight: 800, color: "#15803d" }}>
                            ₹{rec.best_price_per_quintal}
                            <span style={{ fontSize: "0.76rem", fontWeight: 600, color: "var(--ink-dark-muted)" }}>
                              {" "}
                              / quintal
                            </span>
                          </div>
                          <div style={{ fontSize: "0.74rem", color: "var(--ink-dark-muted)" }}>{rec.recorded_date || "Date unavailable"} · {rec.source || "Source unavailable"}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {folderTab === 1 && (
                  <div className="anim-rise grid-2" style={{ marginBottom: 0 }}>
                    <div className="paper-card">
                      <h3 style={{ margin: "0 0 0.35rem" }}>Harvest Revenue Estimator</h3>
                      <p style={{ margin: "0 0 0.9rem", fontSize: "0.82rem", color: "var(--ink-dark-muted)" }}>
                        Estimate gross earnings using the highest saved APMC rate; verify the current rate with the mandi before dispatch.
                      </p>
                      <div className="field" style={{ marginBottom: "0.85rem" }}>
                        <label>Select Crop</label>
                        <select value={calcCode} onChange={(e) => setCalcCode(e.target.value)}>
                          {(data.recommendations || []).map((r) => (
                            <option key={r.crop_code} value={r.crop_code}>
                              {r.crop_name} ({r.crop_code}) — ₹{r.best_price_per_quintal}/qtl
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className="field" style={{ marginBottom: "0.85rem" }}>
                        <label>
                          Harvest Weight: {calcKg.toLocaleString()} kg ({(calcKg / 100).toFixed(1)} qtl)
                        </label>
                        <input
                          type="range"
                          min="200"
                          max="15000"
                          step="100"
                          value={calcKg}
                          onChange={(e) => setCalcKg(Number(e.target.value))}
                          style={{ padding: 0, border: "none", background: "transparent" }}
                        />
                      </div>
                      <div
                        style={{
                          padding: "0.95rem",
                          borderRadius: "14px",
                          background: "#f2efe9",
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                        }}
                      >
                        <div>
                          <div style={{ fontSize: "0.75rem", color: "var(--ink-dark-muted)" }}>
                            Best Market: {selectedCalcRec?.best_market}
                          </div>
                          <div style={{ fontWeight: 700, fontSize: "0.88rem" }}>Estimated Gross Payout</div>
                        </div>
                        <div style={{ fontSize: "1.5rem", fontWeight: 800, color: "#15803d" }}>
                          ₹{estPayout.toLocaleString()}
                        </div>
                      </div>
                    </div>

                    <div className="paper-card dispatch-request-card">
                      <div className="dispatch-card-heading"><span className="dispatch-card-icon" aria-hidden="true">↗</span><div><h3 style={{ margin: "0 0 0.2rem" }}>Request a crop dispatch</h3><p style={{ margin: 0, fontSize: "0.8rem", color: "var(--ink-dark-muted)" }}>Your request is reviewed by the warehouse team before it ships.</p></div></div>
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          runAction(
                            () => postJson("/api/inventory/dispatch", dispatchForm),
                            () => setDispatchForm((f) => ({ ...f, order_id: "" }))
                          );
                        }}
                      >
                        <div className="form-grid">
                          <div className="field">
                            <label>Order ID</label>
                            <input
                              required
                              maxLength={20}
                              placeholder="DSP-105"
                              value={dispatchForm.order_id}
                              onChange={(e) =>
                                setDispatchForm({ ...dispatchForm, order_id: e.target.value })
                              }
                            />
                          </div>
                          <div className="field">
                            <label>Crop</label>
                            <select
                              disabled={!data.inventory?.available_crop_codes?.length}
                              value={dispatchForm.crop_code}
                              onChange={(e) =>
                                setDispatchForm({ ...dispatchForm, crop_code: e.target.value })
                              }
                            >
                              {!data.inventory?.available_crop_codes?.length && <option value="">No unreserved harvest lots</option>}
                              {(data.inventory?.available_crop_codes || []).map((code) => (
                                <option key={code} value={code}>
                                  {code} ({data.inventory?.stock_by_crop?.[code] || 0} kg)
                                </option>
                              ))}
                            </select>
                          </div>
                          <div className="field">
                            <label>Target Market</label>
                            <input
                              required
                              maxLength={80}
                              value={dispatchForm.market_name}
                              onChange={(e) =>
                                setDispatchForm({ ...dispatchForm, market_name: e.target.value })
                              }
                            />
                          </div>
                          <div className="field">
                            <label>Quantity (kg)</label>
                            <input
                              type="number"
                              min="1"
                              max={data.inventory?.stock_by_crop?.[dispatchForm.crop_code] || undefined}
                              step="0.01"
                              required
                              value={dispatchForm.quantity_kg}
                              onChange={(e) =>
                                setDispatchForm({ ...dispatchForm, quantity_kg: e.target.value })
                              }
                            />
                          </div>
                        </div>
                        <div style={{ marginTop: "0.9rem", display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                          <button type="submit" disabled={busy || !data.inventory?.available_crop_codes?.length} className="btn-shine btn-dark">
                            {busy ? "Sending request…" : "Send dispatch request"}
                          </button>
                          <span className="tag tag-amber">Approval required before shipment</span>
                        </div>
                      </form>
                      <div className="client-dispatch-list" aria-live="polite">
                        <div className="client-dispatch-list-title">Your recent requests</div>
                        {(data.dispatches || []).length ? (data.dispatches || []).slice(0, 4).map((order) => (
                          <div key={order.order_id} className="client-dispatch-row">
                            <div><strong>{order.order_id}</strong><span>{order.crop_code} · {order.market_name} · {Number(order.quantity_kg).toLocaleString()} kg</span></div>
                            <span className={`dispatch-status dispatch-status-${String(order.status).toLowerCase()}`}>{order.status}</span>
                          </div>
                        )) : <p className="client-dispatch-empty">No requests yet. Book a dispatch to see its progress here.</p>}
                      </div>
                    </div>
                  </div>
                )}

                {folderTab === 2 && (
                  <div className="anim-rise">
                    <div
                      style={{
                        display: "flex",
                        flexWrap: "wrap",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: "0.75rem",
                        marginBottom: "1rem",
                      }}
                    >
                      <div>
                        <h2 style={{ margin: 0, fontSize: "1.4rem" }}>Regional Weather &amp; Soil Health</h2>
                        <p style={{ margin: "0.2rem 0 0", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>
                          {data.weather_feed?.source === "fallback-sample" ? "Sample weather values · live feed unavailable" : `Source: ${data.weather_feed?.source || "Weather feed"}${data.weather_feed?.cached_at ? ` · updated ${new Date(data.weather_feed.cached_at).toLocaleString()}` : ""}`} · Average Soil pH:{" "}
                          {data.analytics?.weather_data?.overall?.mean_soil_ph}
                        </p>
                      </div>
                      <button
                        type="button"
                        disabled={busy}
                        className="btn-shine btn-violet"
                        onClick={() => runAction(() => postJson("/api/weather/refresh", {}))}
                      >
                        {busy ? "Refreshing forecast…" : "Refresh Open-Meteo"}
                      </button>
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: "0.85rem" }}>
                      {(data.weather_feed?.data || []).map((w) => (
                        <div key={w.district} className="paper-card">
                          <div style={{ fontWeight: 800 }}>{w.district}, {w.state}</div>
                          <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "#15803d", margin: "0.25rem 0" }}>
                            {w.temperature_c} °C
                          </div>
                          <div style={{ fontSize: "0.8rem", color: "var(--ink-dark-muted)" }}>
                            Humidity {w.humidity_pct}% · Rain {w.rainfall_mm} mm · Wind {w.wind_kmh} km/h
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {folderTab === 3 && (
                  <div className="anim-rise">
                    <h2 style={{ margin: "0 0 0.25rem", fontSize: "1.4rem" }}>
                      Seasonal Crop Notes
                    </h2>
                    <p style={{ margin: "0 0 1rem", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>
                      Click any advisory card to read full crop &amp; market guidance.
                    </p>
                    {data.advisory_source === "bs4-advisory-feed" && <p className="tag tag-amber" role="note">Sample guidance for demonstration; confirm recommendations with a local agriculture officer.</p>}
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(250px, 1fr))", gap: "0.85rem" }}>
                      {(data.advisories || []).map((adv) => (
                        <div
                          key={adv.title}
                          className="paper-card"
                          style={{ cursor: "pointer" }}
                          onClick={() => onOpenAdvisory(adv)}
                        >
                          <span className="tag tag-amber">{adv.season}</span>
                          <div style={{ fontWeight: 800, marginTop: "0.55rem" }}>{adv.title}</div>
                          <p style={{ fontSize: "0.82rem", color: "var(--ink-dark-muted)", margin: "0.35rem 0 0" }}>
                            {adv.summary}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </section>

            {/* Brandemic Emerald Radial Glow Closing CTA */}
            <section className="emerald-cta">
              <h2 style={{ margin: 0, fontSize: "clamp(1.4rem, 3vw, 2.2rem)" }}>
                Grow smarter. Export verified records anytime.
              </h2>
              <p style={{ color: "#a7f3d0", maxWidth: 560, margin: "0.65rem auto 1.35rem", fontSize: "0.92rem" }}>
                Review your farm analytics and export your own records without exposing another client’s data.
              </p>
              <div style={{ display: "flex", justifyContent: "center", gap: "0.7rem", flexWrap: "wrap" }}>
                <button
                  type="button"
                  className="btn-shine btn-emerald"
                  onClick={() => navigate("/reports")}
                >
                  View Reports &amp; Charts →
                </button>
                <a className="btn-shine btn-ghost" href="/download/csv">
                  Download My CSV Records
                </a>
                <a className="btn-shine btn-ghost" href="/download/json">Download My JSON Records</a>
              </div>
            </section>
          </div>
        )}

        {/* FARMERS & LAND PAGE */}
        {route === "/farmers" && (
          <div className="anim-rise">
            <h1 style={{ margin: "0 0 0.3rem" }}>Farmers &amp; Land Parcels</h1>
            <p style={{ color: "var(--ink-muted)", margin: "0 0 1.4rem" }}>
              Regex-validated registration synced across CSV, JSON, Text, Pickle &amp; Binary Struct.
            </p>
            <div className="grid-2">
              <div className="dark-card">
                <h3 style={{ marginTop: 0 }}>Register Farmer</h3>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runAction(
                      () => postJson("/api/farmers", farmerForm),
                      () =>
                        setFarmerForm({
                          farmer_id: "",
                          name: "",
                          phone: "",
                          email: "",
                          village: "",
                          district: "",
                          state: "",
                        })
                    );
                  }}
                >
                  <div className="form-grid">
                    <div className="field">
                      <label>Farmer ID (FRM-XXXX)</label>
                      <input
                        required
                        placeholder="FRM-1006"
                        value={farmerForm.farmer_id}
                        onChange={(e) => setFarmerForm({ ...farmerForm, farmer_id: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Full Name</label>
                      <input
                        required
                        placeholder="Ramesh Kulkarni"
                        value={farmerForm.name}
                        onChange={(e) => setFarmerForm({ ...farmerForm, name: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Phone (+91 / 10-digit)</label>
                      <input
                        required
                        placeholder="+919876543210"
                        value={farmerForm.phone}
                        onChange={(e) => setFarmerForm({ ...farmerForm, phone: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Email</label>
                      <input
                        required
                        type="email"
                        placeholder="ramesh@agri.in"
                        value={farmerForm.email}
                        onChange={(e) => setFarmerForm({ ...farmerForm, email: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Village</label>
                      <input
                        required
                        placeholder="Niphad"
                        value={farmerForm.village}
                        onChange={(e) => setFarmerForm({ ...farmerForm, village: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>District</label>
                      <input
                        required
                        placeholder="Nashik"
                        value={farmerForm.district}
                        onChange={(e) => setFarmerForm({ ...farmerForm, district: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>State</label>
                      <input
                        required
                        placeholder="Maharashtra"
                        value={farmerForm.state}
                        onChange={(e) => setFarmerForm({ ...farmerForm, state: e.target.value })}
                      />
                    </div>
                  </div>
                  <div style={{ marginTop: "1rem" }}>
                    <button type="submit" disabled={busy} aria-busy={busy} className="btn-shine btn-emerald">
                      {busy ? "Saving farmer…" : "Add Farmer Profile"}
                    </button>
                  </div>
                </form>
              </div>

              <div className="dark-card">
                <h3 style={{ marginTop: 0 }}>Map Land Parcel</h3>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runAction(
                      () => postJson("/api/lands", landForm),
                      () => setLandForm((f) => ({ ...f, land_id: "", area_hectares: "", location: "" }))
                    );
                  }}
                >
                  <div className="form-grid">
                    <div className="field">
                      <label>Land ID (LND-XXXX)</label>
                      <input
                        required
                        placeholder="LND-2007"
                        value={landForm.land_id}
                        onChange={(e) => setLandForm({ ...landForm, land_id: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Farmer</label>
                      <select
                        value={landForm.farmer_id}
                        onChange={(e) => setLandForm({ ...landForm, farmer_id: e.target.value })}
                      >
                        {(data.farmers || []).map((f) => (
                          <option key={f.farmer_id} value={f.farmer_id}>
                            {f.farmer_id} - {f.name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="field">
                      <label>Area (Hectares)</label>
                      <input
                        required
                        type="number"
                        step="0.01"
                        min="0.1"
                        placeholder="2.5"
                        value={landForm.area_hectares}
                        onChange={(e) => setLandForm({ ...landForm, area_hectares: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Soil Type</label>
                      <input
                        required
                        placeholder="Black Cotton"
                        value={landForm.soil_type}
                        onChange={(e) => setLandForm({ ...landForm, soil_type: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Irrigation Type</label>
                      <input
                        required
                        placeholder="Drip / Canal"
                        value={landForm.irrigation_type}
                        onChange={(e) => setLandForm({ ...landForm, irrigation_type: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Location</label>
                      <input
                        required
                        placeholder="Niphad Plot C"
                        value={landForm.location}
                        onChange={(e) => setLandForm({ ...landForm, location: e.target.value })}
                      />
                    </div>
                  </div>
                  <div style={{ marginTop: "1rem" }}>
                    <button type="submit" disabled={busy} aria-busy={busy} className="btn-shine btn-violet">
                      {busy ? "Saving parcel…" : "Save Land Parcel"}
                    </button>
                  </div>
                </form>
              </div>
            </div>

            <div className="dark-card" style={{ marginBottom: "1.25rem" }}>
              <h3 style={{ marginTop: 0 }}>Registered Farmers ({data.farmers?.length || 0})</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>ID</th><th>Name</th><th>Phone</th><th>Email</th><th>Village</th><th>District</th><th>State</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data.farmers || []).map((f) => (
                      <tr key={f.farmer_id}>
                        <td><span className="tag tag-emerald">{f.farmer_id}</span></td>
                        <td><strong>{f.name}</strong></td>
                        <td>{f.phone}</td>
                        <td>{f.email}</td>
                        <td>{f.village}</td>
                        <td>{f.district}</td>
                        <td>{f.state}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="dark-card">
              <h3 style={{ marginTop: 0 }}>Mapped Land Parcels ({data.lands?.length || 0})</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Land ID</th><th>Farmer</th><th>Area (ha)</th><th>Soil Type</th><th>Irrigation</th><th>Location</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data.lands || []).map((l) => (
                      <tr key={l.land_id}>
                        <td><span className="tag tag-violet">{l.land_id}</span></td>
                        <td>{l.farmer_id}</td>
                        <td><strong>{l.area_hectares}</strong></td>
                        <td>{l.soil_type}</td>
                        <td><span className="tag tag-amber">{l.irrigation_type}</span></td>
                        <td>{l.location}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* CROPS & INVENTORY PAGE */}
        {route === "/crops" && (
          <div className="anim-rise">
            <h1 style={{ margin: "0 0 0.3rem" }}>Crops, Harvests &amp; Inventory Structures</h1>
            <p style={{ color: "var(--ink-muted)", margin: "0 0 1.4rem" }}>
              Manage crop catalog, log seasonal yields, and operate Dict, Set, LIFO Stack &amp; FIFO Queue.
            </p>
            {!isAdmin && (data.farmers || []).length === 0 && (
              <section className="dark-card" role="status" style={{ marginBottom: "1.2rem", borderColor: "var(--emerald)" }}>
                <h2 style={{ margin: "0 0 0.45rem", fontSize: "1.2rem" }}>Set up your farm to unlock these lists</h2>
                <p style={{ color: "var(--ink-muted)", margin: "0 0 1rem" }}>
                  This account is not linked to a farmer profile yet, so Farmer and Land are empty. Register your farmer profile first; it will be linked to this account automatically. Then add a land parcel.
                </p>
                <button type="button" className="btn-shine btn-emerald" onClick={() => navigate("/farmers")}>
                  Set up farmer profile →
                </button>
              </section>
            )}
            {!isAdmin && (data.farmers || []).length > 0 && (data.lands || []).length === 0 && (
              <section className="dark-card" role="status" style={{ marginBottom: "1.2rem", borderColor: "var(--emerald)" }}>
                <h2 style={{ margin: "0 0 0.45rem", fontSize: "1.2rem" }}>Add a land parcel to record a harvest</h2>
                <p style={{ color: "var(--ink-muted)", margin: "0 0 1rem" }}>
                  Your farmer profile is connected. Add a land parcel to fill the Land list and continue with cultivation records.
                </p>
                <button type="button" className="btn-shine btn-emerald" onClick={() => navigate("/farmers")}>
                  Add land parcel →
                </button>
              </section>
            )}
            <div className="grid-2">
              {isAdmin ? <div className="dark-card">
                <h3 style={{ marginTop: 0 }}>Add Crop Master</h3>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runAction(
                      () => postJson("/api/crops", cropForm),
                      () => setCropForm((f) => ({ ...f, crop_code: "", crop_name: "", category: "" }))
                    );
                  }}
                >
                  <div className="form-grid">
                    <div className="field">
                      <label>Crop Code</label>
                      <input
                        required
                        placeholder="GRNT-106"
                        value={cropForm.crop_code}
                        onChange={(e) => setCropForm({ ...cropForm, crop_code: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Crop Name</label>
                      <input
                        required
                        placeholder="Groundnut"
                        value={cropForm.crop_name}
                        onChange={(e) => setCropForm({ ...cropForm, crop_name: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Category</label>
                      <input
                        required
                        placeholder="Oilseed"
                        value={cropForm.category}
                        onChange={(e) => setCropForm({ ...cropForm, category: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Season</label>
                      <select
                        value={cropForm.season}
                        onChange={(e) => setCropForm({ ...cropForm, season: e.target.value })}
                      >
                        <option value="Kharif">Kharif</option>
                        <option value="Rabi">Rabi</option>
                        <option value="Zaid">Zaid</option>
                      </select>
                    </div>
                    <div className="field">
                      <label>Duration (days)</label>
                      <input
                        required
                        type="number"
                        value={cropForm.duration_days}
                        onChange={(e) => setCropForm({ ...cropForm, duration_days: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Ideal Temp (°C)</label>
                      <input
                        required
                        type="number"
                        step="0.1"
                        value={cropForm.ideal_temp_c}
                        onChange={(e) => setCropForm({ ...cropForm, ideal_temp_c: e.target.value })}
                      />
                    </div>
                  </div>
                  <div style={{ marginTop: "1rem" }}>
                    <button type="submit" disabled={busy} aria-busy={busy} className="btn-shine btn-emerald">
                      {busy ? "Saving crop…" : "Add Crop"}
                    </button>
                  </div>
                </form>
              </div> : <div className="dark-card"><h3 style={{ marginTop: 0 }}>Crop Catalog</h3><p style={{ color: "var(--ink-muted)", marginBottom: 0 }}>The crop catalog is maintained by an administrator. Choose an existing crop when recording your harvest.</p></div>}

              <div className="dark-card">
                <h3 style={{ marginTop: 0 }}>Log Cultivation &amp; Harvest</h3>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runAction(
                      () => postJson("/api/cultivations", culForm),
                      () => setCulForm((f) => ({ ...f, record_id: "", area_planted_ha: "", yield_kg: "" }))
                    );
                  }}
                >
                  <div className="form-grid">
                    <div className="field">
                      <label>Record ID (CUL-XXXX)</label>
                      <input
                        required
                        placeholder="CUL-3009"
                        value={culForm.record_id}
                        onChange={(e) => setCulForm({ ...culForm, record_id: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Farmer</label>
                      <select
                        value={culForm.farmer_id}
                        disabled={!data.farmers?.length}
                        onChange={(e) => setCulForm({ ...culForm, farmer_id: e.target.value })}
                      >
                        {!data.farmers?.length && <option value="">Set up a farmer profile first</option>}
                        {(data.farmers || []).map((f) => (
                          <option key={f.farmer_id} value={f.farmer_id}>
                            {f.farmer_id} - {f.name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="field">
                      <label>Land</label>
                      <select
                        value={culForm.land_id}
                        disabled={!data.lands?.length}
                        onChange={(e) => setCulForm({ ...culForm, land_id: e.target.value })}
                      >
                        {!data.lands?.length && <option value="">Add a land parcel first</option>}
                        {(data.lands || []).map((l) => (
                          <option key={l.land_id} value={l.land_id}>
                            {l.land_id} ({l.area_hectares} ha)
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="field">
                      <label>Crop</label>
                      <select
                        value={culForm.crop_code}
                        onChange={(e) => setCulForm({ ...culForm, crop_code: e.target.value })}
                      >
                        {(data.crops || []).map((c) => (
                          <option key={c.crop_code} value={c.crop_code}>
                            {c.crop_code} - {c.crop_name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="field">
                      <label>Season</label>
                      <select
                        value={culForm.season}
                        onChange={(e) => setCulForm({ ...culForm, season: e.target.value })}
                      >
                        <option value="Kharif">Kharif</option>
                        <option value="Rabi">Rabi</option>
                        <option value="Zaid">Zaid</option>
                      </select>
                    </div>
                    <div className="field">
                      <label>Year</label>
                      <input
                        required
                        value={culForm.year}
                        onChange={(e) => setCulForm({ ...culForm, year: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Sowing Date</label>
                      <input
                        required
                        type="date"
                        value={culForm.sowing_date}
                        onChange={(e) => setCulForm({ ...culForm, sowing_date: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Harvest Date</label>
                      <input
                        required
                        type="date"
                        value={culForm.harvest_date}
                        onChange={(e) => setCulForm({ ...culForm, harvest_date: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Planted Area (ha)</label>
                      <input
                        required
                        type="number"
                        step="0.01"
                        min="0.1"
                        value={culForm.area_planted_ha}
                        onChange={(e) => setCulForm({ ...culForm, area_planted_ha: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Yield (kg)</label>
                      <input
                        required
                        type="number"
                        step="0.01"
                        min="1"
                        value={culForm.yield_kg}
                        onChange={(e) => setCulForm({ ...culForm, yield_kg: e.target.value })}
                      />
                    </div>
                  </div>
                  <div style={{ marginTop: "1rem" }}>
                    <button
                      type="submit"
                      disabled={busy || !data.farmers?.length || !data.lands?.length}
                      aria-busy={busy}
                      className="btn-shine btn-violet"
                    >
                      {busy ? "Saving harvest…" : !data.farmers?.length ? "Add farmer profile first" : !data.lands?.length ? "Add land parcel first" : "Save Cultivation Record"}
                    </button>
                  </div>
                </form>
              </div>
            </div>

            <div className="dark-card" style={{ marginBottom: "1.25rem" }}>
              <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", marginBottom: "1rem" }}>
                <h3 style={{ margin: 0 }}>Warehouse Inventory &amp; Pending FIFO Queue</h3>
                <span className="tag tag-amber">
                  {data.inventory?.dispatch_queue?.length || 0} pending admin approval
                </span>
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr><th>Crop Code</th><th>Available Stock (kg)</th></tr>
                  </thead>
                  <tbody>
                    {Object.entries(data.inventory?.stock_by_crop || {}).map(([code, qty]) => (
                      <tr key={code}>
                        <td><span className="tag tag-emerald">{code}</span></td>
                        <td><strong>{Number(qty).toLocaleString()} kg</strong></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="dark-card">
              <h3 style={{ marginTop: 0 }}>Cultivation Records ({data.cultivations?.length || 0})</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>ID</th><th>Farmer</th><th>Land</th><th>Crop</th><th>Season</th><th>Year</th><th>Area</th><th>Yield (kg)</th><th>Yield/ha</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data.cultivations || []).map((c) => (
                      <tr key={c.record_id}>
                        <td><span className="tag tag-violet">{c.record_id}</span></td>
                        <td>{c.farmer_id}</td>
                        <td>{c.land_id}</td>
                        <td>{c.crop_code}</td>
                        <td>{c.season}</td>
                        <td>{c.year}</td>
                        <td>{c.area_planted_ha}</td>
                        <td>{c.yield_kg}</td>
                        <td style={{ color: "var(--emerald)", fontWeight: 700 }}>{c.yield_per_hectare_kg}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* WEATHER & SOIL PAGE */}
        {route === "/weather" && (
          <div className="anim-rise">
            <h1 style={{ margin: "0 0 0.3rem" }}>Weather &amp; Soil NPK Telemetry</h1>
            <p style={{ color: "var(--ink-muted)", margin: "0 0 1.4rem" }}>
              Regional weather feed and district soil fertility observations. Sample values are identified when the live source is unavailable.
            </p>
            <div className="grid-2">
              <div className="dark-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.85rem" }}>
                  <h3 style={{ margin: 0 }}>Regional Weather Snapshot</h3>
                  <button
                    type="button"
                    disabled={busy}
                    className="btn-shine btn-violet"
                    onClick={() => runAction(() => postJson("/api/weather/refresh", {}))}
                  >
                    {busy ? "Refreshing forecast…" : "Refresh Open-Meteo"}
                  </button>
                </div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr><th>District</th><th>Temp</th><th>Humidity</th><th>Rain</th><th>Wind</th></tr>
                    </thead>
                    <tbody>
                      {(data.weather_feed?.data || []).map((w) => (
                        <tr key={w.district}>
                          <td><strong>{w.district}</strong>, {w.state}</td>
                          <td style={{ color: "var(--emerald)", fontWeight: 700 }}>{w.temperature_c}°C</td>
                          <td>{w.humidity_pct}%</td>
                          <td>{w.rainfall_mm} mm</td>
                          <td>{w.wind_kmh} km/h</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {isAdmin ? <div className="dark-card">
                <h3 style={{ marginTop: 0 }}>Log Weather &amp; Soil Observation</h3>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runAction(
                      () => postJson("/api/weather", weatherForm),
                      () => setWeatherForm((f) => ({ ...f, observation_id: "" }))
                    );
                  }}
                >
                  <div className="form-grid">
                    <div className="field">
                      <label>Observation ID (OBS-XXXX)</label>
                      <input
                        required
                        placeholder="OBS-4009"
                        value={weatherForm.observation_id}
                        onChange={(e) => setWeatherForm({ ...weatherForm, observation_id: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>District</label>
                      <input
                        required
                        placeholder="Nashik"
                        value={weatherForm.district}
                        onChange={(e) => setWeatherForm({ ...weatherForm, district: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Season</label>
                      <select
                        value={weatherForm.season}
                        onChange={(e) => setWeatherForm({ ...weatherForm, season: e.target.value })}
                      >
                        <option value="Kharif">Kharif</option>
                        <option value="Rabi">Rabi</option>
                        <option value="Zaid">Zaid</option>
                      </select>
                    </div>
                    <div className="field">
                      <label>Date</label>
                      <input
                        required
                        type="date"
                        value={weatherForm.date}
                        onChange={(e) => setWeatherForm({ ...weatherForm, date: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Rainfall (mm)</label>
                      <input
                        required
                        type="number"
                        step="0.1"
                        value={weatherForm.rainfall_mm}
                        onChange={(e) => setWeatherForm({ ...weatherForm, rainfall_mm: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Temperature (°C)</label>
                      <input
                        required
                        type="number"
                        step="0.1"
                        value={weatherForm.temperature_c}
                        onChange={(e) => setWeatherForm({ ...weatherForm, temperature_c: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Humidity (%)</label>
                      <input
                        required
                        type="number"
                        step="0.1"
                        value={weatherForm.humidity_pct}
                        onChange={(e) => setWeatherForm({ ...weatherForm, humidity_pct: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Soil pH</label>
                      <input
                        required
                        type="number"
                        step="0.1"
                        value={weatherForm.soil_ph}
                        onChange={(e) => setWeatherForm({ ...weatherForm, soil_ph: e.target.value })}
                      />
                    </div>
                  </div>
                  <div style={{ marginTop: "1rem" }}>
                    <button type="submit" disabled={busy} aria-busy={busy} className="btn-shine btn-emerald">
                      {busy ? "Saving observation…" : "Save Observation"}
                    </button>
                  </div>
                </form>
              </div> : <div className="dark-card"><h3 style={{ marginTop: 0 }}>Weather &amp; soil records</h3><p style={{ color: "var(--ink-muted)", marginBottom: 0 }}>You can view observations for your farm area. Ask an administrator to publish or correct shared weather and soil records.</p></div>}
            </div>

            <div className="dark-card">
              <h3 style={{ marginTop: 0 }}>District Soil &amp; Weather Log ({data.weather_soil?.length || 0})</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>ID</th><th>District</th><th>Season</th><th>Date</th><th>Rain</th><th>Temp</th><th>pH</th><th>N / P / K</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data.weather_soil || []).map((w) => (
                      <tr key={w.observation_id}>
                        <td><span className="tag tag-emerald">{w.observation_id}</span></td>
                        <td><strong>{w.district}</strong></td>
                        <td>{w.season}</td>
                        <td>{w.date}</td>
                        <td>{w.rainfall_mm} mm</td>
                        <td>{w.temperature_c}°C</td>
                        <td><span className="tag tag-amber">{w.soil_ph}</span></td>
                        <td>{w.nitrogen_kg_ha} / {w.phosphorus_kg_ha} / {w.potassium_kg_ha}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* MARKET PRICES PAGE */}
        {route === "/market-prices" && (
          <div className="anim-rise">
            <h1 style={{ margin: "0 0 0.3rem" }}>Mandi Prices</h1>
            <p style={{ color: "var(--ink-muted)", margin: "0 0 1.4rem" }}>
              Review recorded rates and their sources. Rates may be stale; confirm with the mandi before booking a dispatch.
            </p>
            <div className="grid-2">
              {!isAdmin && <div className="dark-card"><h3 style={{ marginTop: 0 }}>Market data is read-only</h3><p style={{ color: "var(--ink-muted)", marginBottom: 0 }}>Market prices are shared across client workspaces. An administrator verifies and publishes new rates.</p></div>}
              {isAdmin && <>
              <div className="dark-card">
                      <h3 style={{ marginTop: 0 }}>Import Market Prices (BS4)</h3>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runAction(() => postJson("/api/market-prices/scrape", { source_url: scrapeUrl }));
                  }}
                >
                  <div className="field" style={{ marginBottom: "1rem" }}>
                    <label>Optional approved source URL (leave blank for demonstration data)</label>
                    <input
                      type="url"
                      placeholder="https://agmarknet.gov.in/..."
                      value={scrapeUrl}
                      onChange={(e) => setScrapeUrl(e.target.value)}
                    />
                  </div>
                  <button type="submit" disabled={busy} aria-busy={busy} className="btn-shine btn-violet">
                    {busy ? "Fetching market prices…" : "Fetch &amp; Import Web Prices"}
                  </button>
                </form>
              </div>

              <div className="dark-card">
                <h3 style={{ marginTop: 0 }}>Add Manual Market Price</h3>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runAction(
                      () => postJson("/api/market-prices", priceForm),
                      () => setPriceForm((f) => ({ ...f, price_id: "", price_per_quintal: "", arrivals_tonnes: "" }))
                    );
                  }}
                >
                  <div className="form-grid">
                    <div className="field">
                      <label>Price ID (PRC-XXXX)</label>
                      <input
                        required
                        placeholder="PRC-5015"
                        value={priceForm.price_id}
                        onChange={(e) => setPriceForm({ ...priceForm, price_id: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Crop</label>
                      <select
                        value={priceForm.crop_code}
                        onChange={(e) => {
                          const found = (data.crops || []).find((c) => c.crop_code === e.target.value);
                          setPriceForm({
                            ...priceForm,
                            crop_code: e.target.value,
                            crop_name: found?.crop_name || priceForm.crop_name,
                          });
                        }}
                      >
                        {(data.crops || []).map((c) => (
                          <option key={c.crop_code} value={c.crop_code}>
                            {c.crop_code} - {c.crop_name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="field">
                      <label>Market Name</label>
                      <input
                        required
                        placeholder="Karnal Mandi"
                        value={priceForm.market_name}
                        onChange={(e) => setPriceForm({ ...priceForm, market_name: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>State</label>
                      <input
                        required
                        placeholder="Haryana"
                        value={priceForm.state}
                        onChange={(e) => setPriceForm({ ...priceForm, state: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Price (INR/Qtl)</label>
                      <input
                        required
                        type="number"
                        step="0.01"
                        value={priceForm.price_per_quintal}
                        onChange={(e) => setPriceForm({ ...priceForm, price_per_quintal: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Arrivals (Tonnes)</label>
                      <input
                        required
                        type="number"
                        step="0.1"
                        value={priceForm.arrivals_tonnes}
                        onChange={(e) => setPriceForm({ ...priceForm, arrivals_tonnes: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Recorded Date</label>
                      <input
                        required
                        type="date"
                        value={priceForm.recorded_date}
                        onChange={(e) => setPriceForm({ ...priceForm, recorded_date: e.target.value })}
                      />
                    </div>
                  </div>
                  <div style={{ marginTop: "1rem" }}>
                    <button type="submit" disabled={busy} aria-busy={busy} className="btn-shine btn-emerald">
                      {busy ? "Saving price…" : "Save Market Price"}
                    </button>
                  </div>
                </form>
              </div>
              </>}
            </div>

            <div className="dark-card">
              <h3 style={{ marginTop: 0 }}>All Market Price Records ({data.market_prices?.length || 0})</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Price ID</th><th>Crop</th><th>Market</th><th>State</th><th>Price</th><th>Arrivals</th><th>Date</th><th>Source</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data.market_prices || []).map((p) => (
                      <tr key={p.price_id}>
                        <td><span className="tag tag-emerald">{p.price_id}</span></td>
                        <td>{p.crop_code} · {p.crop_name}</td>
                        <td>{p.market_name}</td>
                        <td>{p.state}</td>
                        <td style={{ color: "var(--amber)", fontWeight: 800 }}>₹{p.price_per_quintal}</td>
                        <td>{p.arrivals_tonnes} T</td>
                        <td>{p.recorded_date}</td>
                        <td><span className="tag tag-violet">{p.source}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* ANALYTICS PAGE */}
        {route === "/analysis" && (
          <div className="anim-rise">
            <h1 style={{ margin: "0 0 0.3rem" }}>NumPy &amp; Pandas Analytics</h1>
            <p style={{ color: "var(--ink-muted)", margin: "0 0 1.4rem" }}>
              Vectorized production KPIs, seasonal climate correlation, soil status, and market price spreads.
            </p>
            <div className="kpi-grid">
              <div className="dark-card">
                <div style={{ fontSize: "0.75rem", color: "var(--ink-muted)" }}>MEAN YIELD / HA</div>
                <div style={{ fontSize: "1.7rem", fontWeight: 800, color: "var(--emerald)" }}>
                  {data.kpis?.mean_yield_per_ha} kg
                </div>
              </div>
              <div className="dark-card">
                <div style={{ fontSize: "0.75rem", color: "var(--ink-muted)" }}>STD DEV (NUMPY)</div>
                <div style={{ fontSize: "1.7rem", fontWeight: 800 }}>{data.kpis?.std_yield_per_ha} kg</div>
              </div>
              <div className="dark-card">
                <div style={{ fontSize: "0.75rem", color: "var(--ink-muted)" }}>75TH PERCENTILE</div>
                <div style={{ fontSize: "1.7rem", fontWeight: 800, color: "var(--amber)" }}>
                  {data.kpis?.p75_yield_per_ha} kg
                </div>
              </div>
              <div className="dark-card">
                <div style={{ fontSize: "0.75rem", color: "var(--ink-muted)" }}>RAINFALL–YIELD CORR</div>
                <div style={{ fontSize: "1.7rem", fontWeight: 800 }}>
                  {data.analytics?.correlation?.rainfall_yield_corr ?? "N/A"}
                </div>
              </div>
            </div>

            <div className="dark-card" style={{ marginBottom: "1.25rem" }}>
              <h3 style={{ marginTop: 0 }}>Crop-Wise Yield Summary (Pandas GroupBy)</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Crop</th><th>Records</th><th>Area (ha)</th><th>Total Yield (kg)</th><th>Avg Yield/ha</th><th>Max Yield/ha</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data.analytics?.yield_data?.by_crop || []).map((r) => (
                      <tr key={r.crop_code}>
                        <td><span className="tag tag-emerald">{r.crop_code}</span> {r.crop_name}</td>
                        <td>{r.records}</td>
                        <td>{r.total_area_ha}</td>
                        <td><strong>{r.total_yield_kg}</strong></td>
                        <td style={{ color: "var(--emerald)", fontWeight: 700 }}>{r.avg_yield_per_ha}</td>
                        <td>{r.max_yield_per_ha}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="dark-card">
              <h3 style={{ marginTop: 0 }}>Market Price Spread &amp; Volatility</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Crop</th><th>Markets</th><th>Min</th><th>Avg</th><th>Max</th><th>Spread</th><th>Std Dev</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data.analytics?.market_data?.by_crop || []).map((m) => (
                      <tr key={m.crop_code}>
                        <td><span className="tag tag-violet">{m.crop_code}</span> {m.crop_name}</td>
                        <td>{m.market_count}</td>
                        <td>₹{m.min_price}</td>
                        <td>₹{m.avg_price}</td>
                        <td>₹{m.max_price}</td>
                        <td style={{ color: "var(--amber)", fontWeight: 800 }}>₹{m.price_spread}</td>
                        <td>{m.std_price}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* REPORTS & EXPORTS PAGE */}
        {route.startsWith("/reports") && (
          <div className="anim-rise">
            <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", marginBottom: "1.25rem" }}>
              <div>
                <h1 style={{ margin: 0 }}>Reports, Matplotlib Charts &amp; Exports</h1>
                <p style={{ color: "var(--ink-muted)", margin: "0.2rem 0 0" }}>
                  Download your farm-scoped CSV and JSON records.
                </p>
              </div>
              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                <a className="btn-shine btn-emerald" href="/download/csv">Export My CSV (.zip)</a>
                <a className="btn-shine btn-ghost" href="/download/json">Export My JSON</a>
              </div>
            </div>

            <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap", marginBottom: "1.25rem" }}>
              {["all", "crop", "season", "market"].map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setReportTab(t)}
                  className={`btn-shine ${reportTab === t ? "btn-violet" : "btn-ghost"}`}
                >
                  {t.toUpperCase()} Report
                </button>
              ))}
            </div>

            <div className="grid-2">
              <div className="dark-card">
                <h3 style={{ marginTop: 0 }}>Crop Production Chart</h3>
                <ReportChart title="Crop Production" src={`/api/reports/charts/${data.reports?.charts?.crop_chart}`} alt="Crop production chart" />
              </div>
              <div className="dark-card">
                <h3 style={{ marginTop: 0 }}>Seasonal Yield Chart</h3>
                <ReportChart title="Seasonal Yield" src={`/api/reports/charts/${data.reports?.charts?.season_chart}`} alt="Seasonal yield chart" />
              </div>
            </div>

            {(reportTab === "all" || reportTab === "market") && (
              <div className="dark-card" style={{ marginBottom: "1.25rem" }}>
                <h3 style={{ marginTop: 0 }}>Market Average Prices Chart</h3>
                <ReportChart title="Market Average Prices" src={`/api/reports/charts/${data.reports?.charts?.market_chart}`} alt="Market average price chart" />
              </div>
            )}

            <div className="dark-card">
              <h3 style={{ marginTop: 0 }}>Binary Struct Verification (data/market_records.bin)</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr><th>Price ID</th><th>Crop Code</th><th>Market Name</th><th>Price</th><th>Arrivals</th><th>Date</th></tr>
                  </thead>
                  <tbody>
                    {(data.reports?.binary_preview || []).map((b) => (
                      <tr key={b.price_id}>
                        <td><span className="tag tag-emerald">{b.price_id}</span></td>
                        <td>{b.crop_code}</td>
                        <td>{b.market_name}</td>
                        <td style={{ color: "var(--amber)", fontWeight: 700 }}>₹{b.price_per_quintal}</td>
                        <td>{b.arrivals_tonnes} T</td>
                        <td>{b.recorded_date}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </main>

      <footer className="kk-footer">
        <div>
          <strong style={{ color: "#fff" }}>KisanKinetic · Group 6</strong>
          <p style={{ margin: "0.4rem 0 0" }}>
            Smart Agriculture &amp; Crop Market Intelligence built with ReactJS + Python Flask + NumPy + Pandas + BeautifulSoup + Matplotlib.
          </p>
        </div>
        <div>
          <strong style={{ color: "#fff" }}>Quick Exports</strong>
          <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap", marginTop: "0.5rem" }}>
            {isAdmin ? <>
            <a href="/download/csv">CSV Bundle</a> · <a href="/download/json">JSON</a> ·{" "}
            <a href="/download/txt">Text Ledger</a> · <a href="/download/bin">Struct Binary</a> ·{" "}
            <a href="/download/pickle">Pickle</a>
            </> : <><a href="/download/csv">My CSV records</a> · <a href="/download/json">My JSON records</a></>}
          </div>
        </div>
        <div>
          <strong style={{ color: "#fff" }}>Account</strong>
          <div style={{ marginTop: "0.5rem", display: "flex", gap: "0.55rem", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn-shine btn-ghost"
              onClick={() => navigate("/")}
            >
              Public Website
            </button>
            <button
              type="button"
              className="btn-shine btn-ghost"
              onClick={onLogout}
            >
              Sign Out
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}
