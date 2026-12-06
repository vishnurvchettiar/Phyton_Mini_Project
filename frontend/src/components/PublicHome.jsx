import React, { useState } from "react";

export default function PublicHome({
  data,
  navigate,
  onLogout,
  onOpenAdvisory,
}) {
  const [folderTab, setFolderTab] = useState(0);
  const [faqOpen, setFaqOpen] = useState(0);
  const [calcCode, setCalcCode] = useState(
    data.recommendations?.[0]?.crop_code || "ONIN-105"
  );
  const [calcKg, setCalcKg] = useState(2500);

  const user = data.user;
  const selectedRec =
    (data.recommendations || []).find((r) => r.crop_code === calcCode) ||
    data.recommendations?.[0];
  const estValue = selectedRec
    ? Math.round((calcKg / 100) * Number(selectedRec.best_price_per_quintal || 0))
    : 0;

  const faqs = [
    {
      q: "How do farmers and FPO clients access their dashboard?",
      a: "Click Sign In or Create Account to enter the Client Portal, where you can register land parcels, log seasonal harvests, track stock, and book APMC mandi dispatches.",
    },
    {
      q: "How does KisanKinetic verify mandi rates and weather data?",
      a: "Market prices are validated and indexed across multiple APMC mandis with robots.txt-compliant BeautifulSoup extraction, while regional weather pulls live telemetry from Open-Meteo.",
    },
    {
      q: "What storage formats are supported once I sign in?",
      a: "Every verified record automatically synchronizes across CSV tables, JSON snapshots, a plain-text ledger, Python Pickle, and 68-byte fixed-width Struct Binary files.",
    },
  ];

  return (
    <div>
      {/* Clean Public Website Header — No Dashboards Exposed Before Login */}
      <header className="kk-header">
        <div className="kk-header-inner">
          <div className="kk-brand" onClick={() => navigate("/")}>
            <span className="kk-logo">KK</span>
            <div>
              <div style={{ fontWeight: 800, fontSize: "0.96rem" }}>KisanKinetic</div>
              <div style={{ fontSize: "0.72rem", color: "var(--ink-muted)" }}>
                Smart Agriculture &amp; Mandi Network
              </div>
            </div>
          </div>

          <nav className="kk-nav" aria-label="Public Website Navigation">
            <a className="kk-nav-btn" href="#live-markets">
              Live Markets
            </a>
            <a className="kk-nav-btn" href="#how-it-works">
              How It Works
            </a>
            <a className="kk-nav-btn" href="#faq">
              FAQ
            </a>
          </nav>

          <div style={{ display: "flex", gap: "0.55rem", flexWrap: "wrap", alignItems: "center" }}>
            {!user ? (
              <>
                <button
                  type="button"
                  className="btn-shine btn-ghost"
                  onClick={() => navigate("/login")}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  className="btn-shine btn-violet"
                  onClick={() => navigate("/register")}
                >
                  Create Account
                </button>
              </>
            ) : (
              <>
                <button
                  type="button"
                  className="btn-shine btn-emerald"
                  onClick={() =>
                    navigate(user.role === "admin" ? "/admin" : "/dashboard")
                  }
                >
                  {user.role === "admin" ? "Go to Admin Dashboard →" : "Go to Client Dashboard →"}
                </button>
                <button
                  type="button"
                  className="btn-shine btn-ghost"
                  onClick={onLogout}
                >
                  Sign Out
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="kk-main">
        {/* Public Kinetic Hero */}
        <section className="kk-hero anim-rise">
          <div className="kk-eyebrow">
            <span className="beacon-dot" />
            <span>
              {data.counts?.farmers} Registered Farms · {data.counts?.active_markets} Active
              APMC Mandis
            </span>
          </div>
          <h1 className="kk-hero-title">
            A smart
            <button
              type="button"
              className="inline-pill"
              onClick={() => navigate(user ? (user.role === "admin" ? "/admin" : "/dashboard") : "/login")}
            >
              🌾 {Number(data.kpis?.total_production_kg || 0).toLocaleString()} kg
            </button>
            platform
            <br />
            shaping
            <button
              type="button"
              className="inline-pill is-violet"
              onClick={() => navigate(user ? "/market-prices" : "/login")}
            >
              ▶ ₹{selectedRec?.best_price_per_quintal || 4950}/qtl
            </button>
            fairer harvests
            <br />
            for every farmer.
          </h1>
          <p className="kk-hero-sub">
            Compare live APMC mandi rates, monitor Open-Meteo regional weather, estimate crop
            revenues, and sign in to manage your farm inventory and dispatch bookings.
          </p>
          <div
            style={{
              marginTop: "1.6rem",
              display: "flex",
              justifyContent: "center",
              gap: "0.75rem",
              flexWrap: "wrap",
            }}
          >
            <button
              type="button"
              className="btn-shine btn-violet"
              onClick={() =>
                navigate(
                  user ? (user.role === "admin" ? "/admin" : "/dashboard") : "/login"
                )
              }
            >
              {user ? "Open My Dashboard →" : "Sign In to Portal →"}
            </button>
            {!user && (
              <button
                type="button"
                className="btn-shine btn-emerald"
                onClick={() => navigate("/register")}
              >
                Register as Client
              </button>
            )}
          </div>
        </section>

        {/* Live Mandi Marquee */}
        <section className="marquee-wrap" aria-label="Public Mandi Rates">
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

        {/* Public Stacked Paper Folder Showcase */}
        <section id="live-markets" className="folder-section paper-scope">
          <div className="folder-tabs" role="tablist">
            {[
              "01 · Live Mandi Rates",
              "02 · Revenue Estimator",
              "03 · Regional Weather",
              "04 · Crop Advisories",
            ].map((label, idx) => (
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
                    gap: "0.8rem",
                    marginBottom: "1rem",
                  }}
                >
                  <div>
                    <h2 style={{ margin: 0, fontSize: "1.4rem" }}>
                      Today’s Top APMC Mandi Rates
                    </h2>
                    <p style={{ margin: "0.2rem 0 0", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>
                      Public snapshot across {data.counts?.active_markets} mandis. Sign in to submit prices or book dispatches.
                    </p>
                  </div>
                  <button
                    type="button"
                    className="btn-shine btn-dark"
                    onClick={() => navigate(user ? "/dashboard" : "/login")}
                  >
                    {user ? "Manage in Portal →" : "Sign In to Book →"}
                  </button>
                </div>

                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
                    gap: "0.85rem",
                  }}
                >
                  {(data.recommendations || []).map((rec, idx) => (
                    <div key={rec.crop_code} className="paper-card">
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <span className="tag tag-violet">{rec.crop_code}</span>
                        <span style={{ fontSize: "0.75rem", color: "var(--ink-dark-muted)" }}>
                          0{idx + 1}
                        </span>
                      </div>
                      <div style={{ fontWeight: 800, fontSize: "1rem", marginTop: "0.5rem" }}>
                        {rec.crop_name}
                      </div>
                      <div style={{ fontSize: "0.82rem", color: "var(--ink-dark-muted)" }}>
                        {rec.best_market} · {rec.state}
                      </div>
                      <div style={{ marginTop: "0.7rem", fontSize: "1.3rem", fontWeight: 800, color: "#15803d" }}>
                        ₹{rec.best_price_per_quintal}
                        <span style={{ fontSize: "0.75rem", color: "var(--ink-dark-muted)", fontWeight: 600 }}>
                          {" "}
                          / qtl
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {folderTab === 1 && (
              <div className="anim-rise grid-2" style={{ marginBottom: 0 }}>
                <div className="paper-card">
                  <h3 style={{ margin: "0 0 0.35rem" }}>Public Harvest Value Estimator</h3>
                  <p style={{ margin: "0 0 0.9rem", fontSize: "0.82rem", color: "var(--ink-dark-muted)" }}>
                    Calculate estimated gross payout before choosing a mandi.
                  </p>
                  <div className="field" style={{ marginBottom: "0.85rem" }}>
                    <label>Crop Variety</label>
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
                      Weight: {calcKg.toLocaleString()} kg ({(calcKg / 100).toFixed(1)} quintals)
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
                        Top Mandi: {selectedRec?.best_market}
                      </div>
                      <div style={{ fontWeight: 700, fontSize: "0.88rem" }}>Estimated Value</div>
                    </div>
                    <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "#15803d" }}>
                      ₹{estValue.toLocaleString()}
                    </div>
                  </div>
                </div>

                <div className="paper-card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
                  <div>
                    <span className="tag tag-amber">Member Workspace</span>
                    <h3 style={{ margin: "0.6rem 0 0.35rem" }}>
                      Want to book a mandi dispatch or log your farm yield?
                    </h3>
                    <p style={{ fontSize: "0.84rem", color: "var(--ink-dark-muted)", lineHeight: 1.6 }}>
                      Client accounts unlock your personal harvest log, land parcel registry, live FIFO
                      dispatch booking, NumPy/Pandas analytics, and 4-format downloads.
                    </p>
                  </div>
                  <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap", marginTop: "1rem" }}>
                    <button
                      type="button"
                      className="btn-shine btn-violet"
                      onClick={() => navigate("/login")}
                    >
                      Sign In
                    </button>
                    <button
                      type="button"
                      className="btn-shine btn-dark"
                      onClick={() => navigate("/register")}
                    >
                      Create Free Client Account
                    </button>
                  </div>
                </div>
              </div>
            )}

            {folderTab === 2 && (
              <div className="anim-rise">
                <h2 style={{ margin: "0 0 0.25rem", fontSize: "1.35rem" }}>
                  Live Regional Weather Hubs
                </h2>
                <p style={{ margin: "0 0 1rem", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>
                  Feed source: {data.weather_feed?.source}
                </p>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: "0.85rem" }}>
                  {(data.weather_feed?.data || []).map((w) => (
                    <div key={w.district} className="paper-card">
                      <div style={{ fontWeight: 800 }}>{w.district}, {w.state}</div>
                      <div style={{ fontSize: "1.4rem", fontWeight: 800, color: "#15803d", margin: "0.2rem 0" }}>
                        {w.temperature_c} °C
                      </div>
                      <div style={{ fontSize: "0.8rem", color: "var(--ink-dark-muted)" }}>
                        Humidity {w.humidity_pct}% · Rain {w.rainfall_mm} mm
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {folderTab === 3 && (
              <div className="anim-rise">
                <h2 style={{ margin: "0 0 0.25rem", fontSize: "1.35rem" }}>
                  Seasonal Crop Advisories
                </h2>
                <p style={{ margin: "0 0 1rem", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>
                  Click any advisory card to read full guidance.
                </p>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "0.85rem" }}>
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

        {/* How It Works */}
        <section id="how-it-works" style={{ margin: "2.5rem 0" }}>
          <h2 style={{ fontSize: "1.65rem", margin: "0 0 1rem" }}>How KisanKinetic Works</h2>
          <div className="kpi-grid">
            <div className="dark-card">
              <span className="tag tag-violet">Step 01</span>
              <h3 style={{ margin: "0.75rem 0 0.35rem" }}>Sign In to Your Role</h3>
              <p style={{ color: "var(--ink-muted)", fontSize: "0.86rem", margin: 0 }}>
                Separate, secure workspaces for Client farmers and platform Admins keep every farm record protected.
              </p>
            </div>
            <div className="dark-card">
              <span className="tag tag-emerald">Step 02</span>
              <h3 style={{ margin: "0.75rem 0 0.35rem" }}>Log Yields &amp; Soil NPK</h3>
              <p style={{ color: "var(--ink-muted)", fontSize: "0.86rem", margin: 0 }}>
                Regex-validated forms capture harvest kg, land area, and soil pH while computing NumPy &amp; Pandas insights.
              </p>
            </div>
            <div className="dark-card">
              <span className="tag tag-amber">Step 03</span>
              <h3 style={{ margin: "0.75rem 0 0.35rem" }}>Book Mandis &amp; Export</h3>
              <p style={{ color: "var(--ink-muted)", fontSize: "0.86rem", margin: 0 }}>
                Submit FIFO dispatch bookings reviewed in real time and export synchronized CSV, JSON, TXT, and Binary files.
              </p>
            </div>
          </div>
        </section>

        {/* FAQ Disclosures */}
        <section id="faq" style={{ margin: "2.5rem 0" }}>
          <h2 style={{ fontSize: "1.65rem", margin: "0 0 1rem" }}>Frequently Asked Questions</h2>
          <div style={{ display: "grid", gap: "0.65rem" }}>
            {faqs.map((item, idx) => (
              <div key={item.q} className="dark-card" style={{ padding: "0.95rem 1.2rem" }}>
                <button
                  type="button"
                  onClick={() => setFaqOpen(faqOpen === idx ? -1 : idx)}
                  style={{
                    width: "100%",
                    background: "transparent",
                    border: "none",
                    color: "#fff",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    fontSize: "0.95rem",
                    fontWeight: 700,
                    cursor: "pointer",
                    textAlign: "left",
                    padding: 0,
                  }}
                >
                  <span>{item.q}</span>
                  <span style={{ color: "var(--emerald)", fontSize: "1.2rem" }}>
                    {faqOpen === idx ? "−" : "+"}
                  </span>
                </button>
                {faqOpen === idx && (
                  <p style={{ color: "var(--ink-muted)", fontSize: "0.86rem", margin: "0.65rem 0 0" }}>
                    {item.a}
                  </p>
                )}
              </div>
            ))}
          </div>
        </section>

        {/* Closing Emerald Glow CTA */}
        <section className="emerald-cta">
          <h2 style={{ margin: 0, fontSize: "clamp(1.45rem, 3vw, 2.2rem)" }}>
            Ready to manage your crops and mandi dispatches?
          </h2>
          <p style={{ color: "#a7f3d0", maxWidth: 540, margin: "0.65rem auto 1.35rem", fontSize: "0.92rem" }}>
            Sign in to access your dedicated Client Dashboard or Admin Console.
          </p>
          <div style={{ display: "flex", justifyContent: "center", gap: "0.75rem", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn-shine btn-emerald"
              onClick={() => navigate(user ? (user.role === "admin" ? "/admin" : "/dashboard") : "/login")}
            >
              {user ? "Enter Dashboard →" : "Sign In Now →"}
            </button>
            {!user && (
              <button
                type="button"
                className="btn-shine btn-ghost"
                onClick={() => navigate("/register")}
              >
                Create Client Account
              </button>
            )}
          </div>
        </section>
      </main>

      <footer className="kk-footer">
        <div>
          <strong style={{ color: "#fff" }}>KisanKinetic · Group 6</strong>
          <p style={{ margin: "0.4rem 0 0" }}>
            Smart Agriculture &amp; Crop Market Intelligence Platform.
          </p>
        </div>
        <div>
          <strong style={{ color: "#fff" }}>Portal Access</strong>
          <div style={{ marginTop: "0.45rem", display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn-shine btn-ghost"
              style={{ padding: "0.4rem 0.9rem", fontSize: "0.78rem" }}
              onClick={() => navigate("/login")}
            >
              Member Login
            </button>
            <button
              type="button"
              className="btn-shine btn-ghost"
              style={{ padding: "0.4rem 0.9rem", fontSize: "0.78rem" }}
              onClick={() => navigate("/register")}
            >
              Client Sign Up
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}
