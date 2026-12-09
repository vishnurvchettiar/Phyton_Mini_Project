import React, { useMemo, useState } from "react";
import { postJson } from "../api.js";

export default function AdminDashboard({
  data,
  dispatchSyncStatus = "connecting",
  navigate,
  onStateUpdate,
  notify,
  onLogout,
}) {
  const [section, setSection] = useState("overview");
  const [clientFilter, setClientFilter] = useState("All");
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(false);
  const [farmerLinks, setFarmerLinks] = useState({});

  async function runAdminAction(fn) {
    setBusy(true);
    try {
      const res = await fn();
      if (res.state) onStateUpdate(res.state);
      notify(res.message || "Admin action completed.", "ok");
    } catch (err) {
      notify(err.message || "Admin action failed.", "err");
    } finally {
      setBusy(false);
    }
  }

  const filteredActivity = useMemo(() => {
    return (data.client_activity || []).filter((item) => {
      const okStatus = clientFilter === "All" || item.status === clientFilter;
      const q = search.trim().toLowerCase();
      const okSearch =
        !q ||
        `${item.actor} ${item.action} ${item.category} ${item.activity_id}`
          .toLowerCase()
          .includes(q);
      return okStatus && okSearch;
    });
  }, [data.client_activity, clientFilter, search]);

  const dispatchQueue = data.inventory?.dispatch_queue || [];
  const nextDispatch = dispatchQueue[0];
  const nextDispatchRecord = nextDispatch
    ? (data.dispatches || []).find((order) => order.order_id === nextDispatch.order_id)
    : null;
  const nextDispatchApproved = nextDispatchRecord?.status === "Approved";

  const navTabs = [
    { id: "overview", label: "All System Overview", badge: null },
    {
      id: "clients",
      label: "Client-Side Activity",
      badge: data.counts?.pending_approvals || 0,
    },
    { id: "farmers", label: "Farmers & Land", badge: data.counts?.farmers || 0 },
    {
      id: "inventory",
      label: "Crops, Harvests & Queue",
      badge: data.counts?.pending_dispatches || 0,
    },
    { id: "markets", label: "Mandis & Weather/Scraper", badge: data.counts?.market_prices || 0 },
    { id: "storage", label: "Reports & 4-Format Storage", badge: null },
  ];

  return (
    <div className="admin-shell">
      {/* Admin Design 1 · Obsidian Control Persistent Side Panel (NO Hide Panel Button) */}
      <aside className="admin-sidebar" aria-label="Admin Navigation">
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
            <span
              className="kk-logo"
              style={{ background: "var(--violet)", boxShadow: "0 6px 18px rgba(84,49,208,0.35)" }}
            >
              AD
            </span>
            <div>
              <div style={{ fontWeight: 800, fontSize: "0.96rem" }}>Obsidian Admin</div>
              <div style={{ fontSize: "0.73rem", color: "var(--emerald)" }}>
                Full System &amp; Client Oversight
              </div>
            </div>
          </div>

          <nav className="admin-nav">
            {navTabs.map((tab) => (
              <button
                key={tab.id}
                type="button"
                className={`admin-nav-item ${section === tab.id ? "is-active" : ""}`}
                onClick={() => setSection(tab.id)}
              >
                <span>{tab.label}</span>
                {tab.badge !== null && (
                  <span
                    className="tag"
                    style={{
                      background:
                        section === tab.id ? "rgba(255,255,255,0.22)" : "rgba(56,198,127,0.15)",
                      color: section === tab.id ? "#fff" : "var(--emerald)",
                      fontSize: "0.7rem",
                    }}
                  >
                    {tab.badge}
                  </span>
                )}
              </button>
            ))}
          </nav>
        </div>

        <div
          style={{
            marginTop: "1.5rem",
            padding: "0.85rem",
            borderRadius: "14px",
            background: "rgba(18, 58, 43, 0.45)",
            border: "1px solid rgba(56, 198, 127, 0.25)",
            fontSize: "0.78rem",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "0.45rem", fontWeight: 700, color: "var(--emerald)" }}>
            <span className="beacon-dot" />
            Client Portal Connected
          </div>
          <div style={{ color: "var(--ink-muted)", marginTop: "0.25rem" }}>
            {data.counts?.farmers} Farmers · {data.counts?.pending_dispatches} FIFO Orders
          </div>
          <button
            type="button"
            className="btn-shine btn-ghost"
            style={{ width: "100%", marginTop: "0.7rem", padding: "0.45rem 0.75rem", fontSize: "0.76rem" }}
            onClick={() => navigate("/")}
          >
            Public Website
          </button>
          <button
            type="button"
            className="btn-shine btn-ghost"
            style={{ width: "100%", marginTop: "0.45rem", padding: "0.45rem 0.75rem", fontSize: "0.76rem" }}
            onClick={onLogout}
          >
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Admin Workspace */}
      <div className="admin-main">
        <header className="admin-topbar">
          <div>
            <div style={{ fontWeight: 800, fontSize: "1.05rem" }}>
              Admin Control · System &amp; Client-Side Monitor
            </div>
            <div style={{ fontSize: "0.76rem", color: "var(--ink-muted)" }}>
              Live visibility into every farmer, booking, crop yield, mandi scrape, and 4-format storage file.
            </div>
          </div>
          <div style={{ display: "flex", gap: "0.55rem", flexWrap: "wrap" }}>
            <span className={`tag ${dispatchSyncStatus === "connected" ? "tag-emerald" : "tag-amber"}`} role="status" aria-live="polite">
              {dispatchSyncStatus === "connected" ? "Dispatch updates connected" : "Reconnecting to dispatch updates…"}
            </span>
            <button
              type="button"
              disabled={busy}
              className="btn-shine btn-violet"
              onClick={() => runAdminAction(() => postJson("/api/admin/sync", {}))}
            >
              Sync All 4 Formats
            </button>
            <button
              type="button"
              className="btn-shine btn-emerald"
              onClick={() => navigate("/dashboard")}
            >
              Inspect Client View
            </button>
            <button
              type="button"
              className="btn-shine btn-ghost"
              onClick={onLogout}
            >
              Sign Out
            </button>
          </div>
        </header>

        <main className="admin-content anim-rise">
          {/* Top System & Client KPIs */}
          <section className="kpi-grid">
            <div className="dark-card">
              <div style={{ fontSize: "0.72rem", color: "var(--ink-muted)", fontWeight: 700 }}>
                CLIENT FARMERS &amp; LANDS
              </div>
              <div style={{ fontSize: "1.75rem", fontWeight: 800, marginTop: "0.25rem" }}>
                {data.counts?.farmers} Farmers
              </div>
              <div style={{ fontSize: "0.78rem", color: "var(--emerald)" }}>
                {data.counts?.lands} mapped parcels ({data.kpis?.total_area_ha} ha)
              </div>
            </div>
            <div className="dark-card">
              <div style={{ fontSize: "0.72rem", color: "var(--ink-muted)", fontWeight: 700 }}>
                CLIENT BOOKINGS (FIFO)
              </div>
              <div style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--amber)", marginTop: "0.25rem" }}>
                {data.counts?.pending_dispatches} Queued
              </div>
              <div style={{ fontSize: "0.78rem", color: "var(--ink-muted)" }}>
                {data.counts?.pending_approvals} pending approvals
              </div>
            </div>
            <div className="dark-card">
              <div style={{ fontSize: "0.72rem", color: "var(--ink-muted)", fontWeight: 700 }}>
                TOTAL WAREHOUSE HARVEST
              </div>
              <div style={{ fontSize: "1.75rem", fontWeight: 800, color: "var(--emerald)", marginTop: "0.25rem" }}>
                {Number(data.kpis?.total_production_kg || 0).toLocaleString()} kg
              </div>
              <div style={{ fontSize: "0.78rem", color: "var(--ink-muted)" }}>
                Mean {data.kpis?.mean_yield_per_ha} kg/ha
              </div>
            </div>
            <div className="dark-card">
              <div style={{ fontSize: "0.72rem", color: "var(--ink-muted)", fontWeight: 700 }}>
                MANDI &amp; WEATHER RECORDS
              </div>
              <div style={{ fontSize: "1.75rem", fontWeight: 800, marginTop: "0.25rem" }}>
                {(data.counts?.market_prices || 0) + (data.counts?.weather_soil || 0)}
              </div>
              <div style={{ fontSize: "0.78rem", color: "var(--ink-muted)" }}>
                {data.counts?.market_prices} mandis · {data.counts?.weather_soil} soil logs
              </div>
            </div>
          </section>

          {/* OVERVIEW & CLIENT ACTIVITY: Brandemic #f2efe9 Paper Inspection Card */}
          {(section === "overview" || section === "clients") && (
            <section className="folder-body paper-scope anim-rise" style={{ borderRadius: "22px", marginBottom: "1.5rem" }}>
              <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.8rem", marginBottom: "1rem" }}>
                <div>
                  <h2 style={{ margin: 0, fontSize: "1.35rem" }}>
                    Live Client-Side Activity &amp; Bookings
                  </h2>
                  <p style={{ margin: "0.2rem 0 0", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>
                    Every action performed on the client website (registrations, harvests, weather refreshes, bookings) appears here in real time.
                  </p>
                </div>
                <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                  {["All", "Pending", "Approved", "Synced", "Active"].map((status) => (
                    <button
                      key={status}
                      type="button"
                      className="btn-shine"
                      onClick={() => setClientFilter(status)}
                      style={{
                        padding: "0.4rem 0.85rem",
                        fontSize: "0.76rem",
                        background: clientFilter === status ? "var(--ink-dark)" : "#fff",
                        color: clientFilter === status ? "#fff" : "var(--ink-dark)",
                        borderColor: "var(--border-light)",
                      }}
                    >
                      {status}
                    </button>
                  ))}
                </div>
              </div>

              <div className="field" style={{ maxWidth: 360, marginBottom: "1rem" }}>
                <input
                  type="search"
                  aria-label="Search client activity"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search client name, farmer ID, booking, or action..."
                />
              </div>

              <div style={{ display: "grid", gap: "0.65rem" }}>
                {filteredActivity.map((act) => (
                  <div
                    key={act.activity_id}
                    className="paper-card"
                    style={{
                      display: "flex",
                      flexWrap: "wrap",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: "0.75rem",
                    }}
                  >
                    <div>
                      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "0.45rem" }}>
                        <span className="tag tag-violet">{act.activity_id}</span>
                        <strong>{act.actor}</strong>
                        <span className="tag tag-amber">{act.category}</span>
                        <span style={{ fontSize: "0.74rem", color: "var(--ink-dark-muted)" }}>
                          {act.timestamp}
                        </span>
                      </div>
                      <div style={{ fontSize: "0.86rem", color: "var(--ink-dark-muted)", marginTop: "0.3rem" }}>
                        {act.action}
                      </div>
                    </div>

                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                      <span
                        className={`tag ${
                          act.status === "Pending" ? "tag-amber" : "tag-emerald"
                        }`}
                      >
                        {act.status}
                      </span>
                      {act.status === "Pending" && (
                        <button
                          type="button"
                          disabled={busy}
                          className="btn-shine btn-violet"
                          style={{ padding: "0.38rem 0.85rem", fontSize: "0.76rem" }}
                          onClick={() =>
                            runAdminAction(() =>
                              postJson(`/api/admin/activity/${act.activity_id}/approve`, {})
                            )
                          }
                        >
                          Approve
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* REGISTERED ACCOUNTS (CLIENTS & ADMINS) */}
          {section === "clients" && (
            <div className="dark-card" style={{ marginBottom: "1.5rem" }}>
              <h3 style={{ marginTop: 0 }}>
                Registered Portal Accounts ({data.users?.length || 0})
              </h3>
              <p style={{ color: "var(--ink-muted)", fontSize: "0.82rem", marginTop: "-0.4rem" }}>
                Link existing farm records here after verifying the client’s identity.
              </p>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>User ID</th>
                      <th>Name</th>
                      <th>Email</th>
                      <th>Role</th>
                      <th>Farmer ID</th>
                      <th>Farm access</th>
                      <th>Last Login</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data.users || []).map((u) => (
                      <tr key={u.user_id}>
                        <td><span className="tag tag-violet">{u.user_id}</span></td>
                        <td><strong>{u.name}</strong></td>
                        <td>{u.email}</td>
                        <td>
                          <span className={`tag ${u.role === "admin" ? "tag-amber" : "tag-emerald"}`}>
                            {u.role}
                          </span>
                        </td>
                        <td>{u.farmer_id || "—"}</td>
                        <td>
                          {u.role !== "client" ? "—" : u.farmer_id ? (
                            <span className="tag tag-emerald">Linked</span>
                          ) : (
                            <div style={{ display: "flex", gap: "0.4rem", minWidth: 250 }}>
                              <select
                                aria-label={`Choose farmer profile for ${u.name}`}
                                value={farmerLinks[u.user_id] || ""}
                                onChange={(event) => setFarmerLinks((current) => ({ ...current, [u.user_id]: event.target.value }))}
                              >
                                <option value="">Select profile…</option>
                                {(data.farmers || []).filter((farmer) => !(data.users || []).some((account) => account.user_id !== u.user_id && account.farmer_id === farmer.farmer_id)).map((farmer) => (
                                  <option key={farmer.farmer_id} value={farmer.farmer_id}>{farmer.farmer_id} · {farmer.name}</option>
                                ))}
                              </select>
                              <button
                                type="button"
                                className="btn-shine btn-emerald"
                                disabled={busy || !farmerLinks[u.user_id]}
                                onClick={() => runAdminAction(() => postJson(`/api/admin/users/${encodeURIComponent(u.user_id)}/link-farmer`, { farmer_id: farmerLinks[u.user_id] }))}
                              >
                                Link
                              </button>
                            </div>
                          )}
                        </td>
                        <td>{u.last_login || "Never"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* OVERVIEW QUICK GRID OR FULL FARMERS/LAND VIEW */}
          {(section === "overview" || section === "farmers") && (
            <div className="grid-2">
              <div className="dark-card">
                <h3 style={{ marginTop: 0 }}>All Client Farmers ({data.farmers?.length || 0})</h3>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr><th>ID</th><th>Name</th><th>District</th><th>Phone</th></tr>
                    </thead>
                    <tbody>
                      {(data.farmers || []).map((f) => (
                        <tr key={f.farmer_id}>
                          <td><span className="tag tag-emerald">{f.farmer_id}</span></td>
                          <td><strong>{f.name}</strong></td>
                          <td>{f.district}, {f.state}</td>
                          <td>{f.phone}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="dark-card">
                <h3 style={{ marginTop: 0 }}>All Land Parcels ({data.lands?.length || 0})</h3>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr><th>Land ID</th><th>Farmer</th><th>Area</th><th>Soil &amp; Irrigation</th></tr>
                    </thead>
                    <tbody>
                      {(data.lands || []).map((l) => (
                        <tr key={l.land_id}>
                          <td><span className="tag tag-violet">{l.land_id}</span></td>
                          <td>{l.farmer_id}</td>
                          <td>{l.area_hectares} ha</td>
                          <td>{l.soil_type} · {l.irrigation_type}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* INVENTORY, QUEUE & CULTIVATIONS */}
          {(section === "overview" || section === "inventory") && (
            <div className="dark-card" style={{ marginBottom: "1.25rem" }}>
              <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", marginBottom: "1rem" }}>
                <div>
                  <h3 style={{ margin: 0 }}>Warehouse Inventory &amp; Client Dispatch Queue</h3>
                  <div style={{ fontSize: "0.8rem", color: "var(--ink-muted)" }}>
                    Process client FIFO shipments or pop the LIFO audit stack.
                  </div>
                </div>
                <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                  <button
                    type="button"
                    disabled={busy}
                    className="btn-shine btn-ghost"
                    onClick={() => runAdminAction(() => postJson("/api/inventory/undo", {}))}
                  >
                    Pop Undo Stack
                  </button>
                  <button
                    type="button"
                    disabled={busy || !nextDispatchApproved}
                    className="btn-shine btn-emerald"
                    onClick={() =>
                      runAdminAction(() => postJson("/api/inventory/process-dispatch", {}))
                    }
                  >
                    {nextDispatchApproved
                      ? `Dispatch Next (${dispatchQueue.length})`
                      : nextDispatch
                        ? "Approval required"
                        : "Dispatch Next (0)"}
                  </button>
                </div>
              </div>
              {nextDispatch && !nextDispatchApproved && (
                <div
                  role="status"
                  style={{
                    display: "flex",
                    flexWrap: "wrap",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: "0.6rem",
                    padding: "0.7rem 0.85rem",
                    marginBottom: "1rem",
                    border: "1px solid rgba(225,170,70,0.35)",
                    borderRadius: "12px",
                    background: "rgba(225,170,70,0.08)",
                    color: "var(--ink-muted)",
                    fontSize: "0.84rem",
                  }}
                >
                  <span>
                    {nextDispatchRecord?.status === "Pending"
                      ? `${nextDispatch.order_id} needs approval before it can ship.`
                      : `Could not verify approval for ${nextDispatch.order_id}. Review the request before shipping.`}
                  </span>
                  <button
                    type="button"
                    className="btn-shine btn-violet"
                    style={{ padding: "0.4rem 0.8rem", fontSize: "0.76rem" }}
                    onClick={() => {
                      setClientFilter("Pending");
                      setSection("clients");
                    }}
                  >
                    Review approval →
                  </button>
                </div>
              )}

              <div className="grid-2" style={{ marginBottom: 0 }}>
                <div>
                  <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--ink-muted)", marginBottom: "0.5rem" }}>
                    STOCK BY CROP (DICT)
                  </div>
                  {Object.entries(data.inventory?.stock_by_crop || {}).map(([code, qty]) => (
                    <div key={code} style={{ marginBottom: "0.65rem" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.82rem", marginBottom: "0.25rem" }}>
                        <strong>{code}</strong>
                        <span style={{ color: "var(--emerald)" }}>{Number(qty).toLocaleString()} kg</span>
                      </div>
                      <div className="progress-track" style={{ background: "rgba(255,255,255,0.08)" }}>
                        <div
                          className="progress-fill"
                          style={{ width: `${Math.min(100, Math.round((Number(qty) / 72000) * 100))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>

                <div>
                  <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--ink-muted)", marginBottom: "0.5rem" }}>
                    CLIENT DISPATCH QUEUE (FIFO DEQUE)
                  </div>
                  {(data.inventory?.dispatch_queue || []).length === 0 ? (
                    <div style={{ fontSize: "0.84rem", color: "var(--ink-muted)" }}>
                      No pending client dispatches in queue.
                    </div>
                  ) : (
                    <div style={{ display: "grid", gap: "0.5rem" }}>
                      {data.inventory.dispatch_queue.map((q) => (
                        <div
                          key={q.order_id}
                          style={{
                            padding: "0.65rem 0.85rem",
                            borderRadius: "12px",
                            background: "rgba(255,255,255,0.04)",
                            border: "1px solid var(--border-dark)",
                            display: "flex",
                            justifyContent: "space-between",
                            fontSize: "0.84rem",
                          }}
                        >
                          <span>
                            <strong style={{ color: "var(--amber)" }}>{q.order_id}</strong> · {q.crop_code} → {q.market_name}
                          </span>
                          <strong>{q.quantity_kg} kg</strong>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* MANDIS, WEATHER & SCRAPER */}
          {section === "markets" && (
            <div className="grid-2">
              <div className="dark-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.85rem" }}>
                  <h3 style={{ margin: 0 }}>Mandi Prices ({data.market_prices?.length || 0})</h3>
                  <button
                    type="button"
                    disabled={busy}
                    className="btn-shine btn-violet"
                    onClick={() => runAdminAction(() => postJson("/api/market-prices/scrape", {}))}
                  >
                    Run BS4 Scraper
                  </button>
                </div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr><th>ID</th><th>Crop</th><th>Mandi</th><th>Price</th><th>Source</th></tr>
                    </thead>
                    <tbody>
                      {(data.market_prices || []).map((p) => (
                        <tr key={p.price_id}>
                          <td><span className="tag tag-emerald">{p.price_id}</span></td>
                          <td>{p.crop_name}</td>
                          <td>{p.market_name}</td>
                          <td style={{ color: "var(--amber)", fontWeight: 700 }}>₹{p.price_per_quintal}</td>
                          <td>{p.source}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="dark-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.85rem" }}>
                  <h3 style={{ margin: 0 }}>Weather &amp; Soil ({data.weather_soil?.length || 0})</h3>
                  <button
                    type="button"
                    disabled={busy}
                    className="btn-shine btn-emerald"
                    onClick={() => runAdminAction(() => postJson("/api/weather/refresh", {}))}
                  >
                    Refresh Open-Meteo
                  </button>
                </div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr><th>ID</th><th>District</th><th>Season</th><th>Rain</th><th>Soil pH</th></tr>
                    </thead>
                    <tbody>
                      {(data.weather_soil || []).map((w) => (
                        <tr key={w.observation_id}>
                          <td><span className="tag tag-violet">{w.observation_id}</span></td>
                          <td>{w.district}</td>
                          <td>{w.season}</td>
                          <td>{w.rainfall_mm} mm</td>
                          <td>{w.soil_ph}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* REPORTS & 4-FORMAT STORAGE */}
          {(section === "overview" || section === "storage") && (
            <div className="dark-card">
              <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", marginBottom: "1rem" }}>
                <h3 style={{ margin: 0 }}>Multi-Format Persistence &amp; Exports</h3>
                <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap" }}>
                  <a className="btn-shine btn-emerald" href="/download/csv">CSV (.zip)</a>
                  <a className="btn-shine btn-ghost" href="/download/json">JSON</a>
                  <a className="btn-shine btn-ghost" href="/download/txt">TXT</a>
                  <a className="btn-shine btn-violet" href="/download/bin">Struct (.bin)</a>
                  <a className="btn-shine btn-ghost" href="/download/pickle">Pickle (.pkl)</a>
                </div>
              </div>

              <div className="table-wrap" style={{ marginBottom: "1rem" }}>
                <table>
                  <thead>
                    <tr><th>Format</th><th>Location</th><th>Status</th></tr>
                  </thead>
                  <tbody>
                    {(data.storage_status || []).map((s) => (
                      <tr key={s.format}>
                        <td><strong>{s.format}</strong></td>
                        <td><code>{s.path}</code></td>
                        <td><span className="tag tag-emerald">{s.status}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {section === "storage" && (
                <div className="grid-2" style={{ marginBottom: 0 }}>
                  <img className="chart-img" src={`/api/reports/charts/${data.reports?.charts?.crop_chart}`} alt="Crop chart" />
                  <img className="chart-img" src={`/api/reports/charts/${data.reports?.charts?.market_chart}`} alt="Market chart" />
                </div>
              )}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
