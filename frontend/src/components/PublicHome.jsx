import React, { useState } from "react";

const CROP_VISUALS = [
  "linear-gradient(135deg, #1b4332 0%, #0f241c 100%)",
  "linear-gradient(135deg, #3b1d5e 0%, #191326 100%)",
  "linear-gradient(135deg, #5c3a11 0%, #1f160c 100%)",
  "linear-gradient(135deg, #14453d 0%, #0c1f21 100%)",
  "linear-gradient(135deg, #364f18 0%, #151d0d 100%)",
];

const HUB_ITEMS = [
  { city: "Nashik, MH", soil: "Black Cotton · pH 6.9", highlight: "Onion Hub" },
  { city: "Ludhiana, PB", soil: "Alluvial Loam · pH 7.2", highlight: "Wheat & Paddy" },
  { city: "Thanjavur, TN", soil: "Deltaic Clay · pH 6.6", highlight: "Cauvery Rice" },
  { city: "Indore, MP", soil: "Medium Black · pH 7.1", highlight: "Soybean Belt" },
  { city: "Davangere, KA", soil: "Red Loam · pH 6.4", highlight: "Maize Corridor" },
];

const CAPABILITIES = [
  {
    code: "01",
    tag: "Analytics",
    title: "NumPy & Pandas Yield Engine",
    desc: "Computes mean yield per hectare, standard deviation, 75th percentile benchmarks, and climate-yield correlations automatically.",
  },
  {
    code: "02",
    tag: "Inventory",
    title: "Dict, Set, Stack & FIFO Queue",
    desc: "Tracks real-time warehouse stock by crop code, unique active mandis, LIFO undo audits, and FIFO dispatch shipments.",
  },
  {
    code: "03",
    tag: "Live Feeds",
    title: "Open-Meteo & BS4 Web Scraper",
    desc: "Polite robots.txt-verified BeautifulSoup extraction for APMC mandi tables paired with live 4-district weather telemetry.",
  },
  {
    code: "04",
    tag: "Validation",
    title: "Compiled Regex Guardrails",
    desc: "Validates Farmer IDs, Land IDs, +91 mobile numbers, ISO dates, soil pH bounds, and market prices on every submission.",
  },
  {
    code: "05",
    tag: "Charts",
    title: "Matplotlib Visual Reports",
    desc: "Generates crop-wise production, seasonal productivity, and market price charts alongside tabular reports.",
  },
  {
    code: "06",
    tag: "Persistence",
    title: "Simultaneous 4-Format Sync",
    desc: "Every write saves cleanly into CSV tables, JSON snapshots, a plain-text ledger, Python Pickle, and 68-byte Struct Binary.",
  },
];

const STORIES = [
  {
    quote:
      "Comparing Lasalgaon and Pimpalgaon rates in one view helped our Nashik onion lot earn ₹130 more per quintal.",
    author: "Arjun Deshmukh",
    meta: "Niphad, Nashik · 5.0 ha mapped",
  },
  {
    quote:
      "Logging our Rabi wheat and Kharif paddy harvests automatically updates warehouse stock and keeps CSV and binary ledgers ready.",
    author: "Harpreet Singh",
    meta: "Jagraon, Ludhiana · 4.5 ha mapped",
  },
  {
    quote:
      "Live weather alerts paired with soil pH and NPK tracking give our Cauvery delta plots timely irrigation confidence.",
    author: "Kavitha Rajan",
    meta: "Kumbakonam, Thanjavur · 2.8 ha mapped",
  },
];

export default function PublicHome({
  data,
  navigate,
  onLogout,
  onOpenAdvisory,
}) {
  const [folderTab, setFolderTab] = useState(0);
  const [seasonFilter, setSeasonFilter] = useState("All");
  const [faqOpen, setFaqOpen] = useState(0);
  const [calcCode, setCalcCode] = useState(
    data.recommendations?.[0]?.crop_code || "ONIN-105"
  );
  const [calcKg, setCalcKg] = useState(2500);

  const user = data.user;
  const crops = data.crops || [];
  const recs = data.recommendations || [];
  const cropSeasonMap = Object.fromEntries(crops.map((c) => [c.crop_code, c.season]));
  const filteredRecs = recs.filter(
    (r) => seasonFilter === "All" || (cropSeasonMap[r.crop_code] || "Kharif") === seasonFilter
  );

  const selectedRec = recs.find((r) => r.crop_code === calcCode) || recs[0];
  const estValue = selectedRec
    ? Math.round((calcKg / 100) * Number(selectedRec.best_price_per_quintal || 0))
    : 0;

  const faqs = [
    {
      q: "How do farmers and FPO clients access their dashboard?",
      a: "Click Sign In or Create Account to enter the Client Dashboard, where you can register land parcels, log seasonal harvests, track stock, and book APMC mandi dispatches.",
    },
    {
      q: "How are farm records kept private?",
      a: "Farm workspaces are protected by account permissions. Each client sees their own farm, harvest, field observations, and dispatch requests; operational review tools require a separately authorized account.",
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
      {/* Proper Public Website Header (No Admin or Internal Dashboards Exposed) */}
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
            <a className="kk-nav-btn" href="#crops-showcase">
              Crops
            </a>
            <a className="kk-nav-btn" href="#live-markets">
              Live Markets
            </a>
            <a className="kk-nav-btn" href="#capabilities">
              Capabilities
            </a>
            <a className="kk-nav-btn" href="#stories">
              Stories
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
                  Get Started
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
                  {user.role === "admin" ? "Open Admin Console →" : "My Client Dashboard →"}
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
        {/* Hero Backdrop & Brandemic Kinetic Headline */}
        <section className="hero-backdrop kk-hero anim-rise">
          <div className="kk-eyebrow">
            <span className="beacon-dot" />
            <span>
              {data.counts?.farmers} Registered Farms · {data.counts?.active_markets} Active APMC
              Mandis · Live Open-Meteo Sync
            </span>
          </div>

          <h1 className="kk-hero-title">
            A smart
            <button
              type="button"
              className="inline-pill"
              onClick={() =>
                navigate(
                  user ? (user.role === "admin" ? "/admin" : "/dashboard") : "/login"
                )
              }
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
            Turn field yields, regional weather, and soil NPK telemetry into clear selling
            decisions. Compare top APMC mandi prices in seconds and synchronize every harvest
            across 4 verified storage formats.
          </p>

          <div
            style={{
              marginTop: "1.65rem",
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
                Create Farmer Account
              </button>
            )}
            <a className="btn-shine btn-ghost" href="#live-markets">
              Explore Mandi Rates
            </a>
          </div>

          {/* Trust & Live Scale Strip */}
          <div className="trust-strip">
            <div>
              <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "#fff" }}>
                {Number(data.kpis?.total_production_kg || 0).toLocaleString()} kg
              </div>
              <div style={{ fontSize: "0.75rem", color: "var(--ink-muted)" }}>
                Verified Harvest Output
              </div>
            </div>
            <div>
              <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "var(--emerald)" }}>
                {data.kpis?.mean_yield_per_ha} kg/ha
              </div>
              <div style={{ fontSize: "0.75rem", color: "var(--ink-muted)" }}>
                Mean Productivity (NumPy)
              </div>
            </div>
            <div>
              <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "var(--amber)" }}>
                {data.counts?.active_markets} Mandis
              </div>
              <div style={{ fontSize: "0.75rem", color: "var(--ink-muted)" }}>
                Live APMC Price Coverage
              </div>
            </div>
            <div>
              <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "#c4b5fd" }}>
                4 Formats
              </div>
              <div style={{ fontSize: "0.75rem", color: "var(--ink-muted)" }}>
                CSV · JSON · TXT · Binary
              </div>
            </div>
          </div>
        </section>

        {/* Two-Row Counter-Scrolling Edge-Faded Marquee */}
        <section className="marquee-wrap" aria-label="Public Mandi & Hub Ticker">
          <div className="marquee-track" style={{ marginBottom: "0.65rem" }}>
            {[...recs, ...recs, ...recs].map((rec, idx) => (
              <div key={`${rec.crop_code}-${idx}`} className="marquee-chip">
                <span style={{ color: "var(--emerald)", fontWeight: 800 }}>
                  {rec.crop_name}
                </span>
                <span style={{ color: "var(--ink-muted)" }}>{rec.best_market}</span>
                <span style={{ color: "var(--amber)", fontWeight: 800 }}>
                  ₹{rec.best_price_per_quintal}/qtl
                </span>
              </div>
            ))}
          </div>
          <div className="marquee-track is-reverse">
            {[...HUB_ITEMS, ...HUB_ITEMS, ...HUB_ITEMS].map((hub, idx) => (
              <div key={`${hub.city}-${idx}`} className="marquee-chip">
                <span style={{ color: "#c4b5fd", fontWeight: 800 }}>{hub.city}</span>
                <span style={{ color: "var(--ink-muted)" }}>{hub.soil}</span>
                <span style={{ color: "var(--emerald)", fontWeight: 700 }}>{hub.highlight}</span>
              </div>
            ))}
          </div>
        </section>

        {/* Featured Crop Markets Deck */}
        <section id="crops-showcase" style={{ margin: "2.5rem 0" }}>
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              justifyContent: "space-between",
              alignItems: "flex-end",
              gap: "1rem",
              marginBottom: "1.25rem",
            }}
          >
            <div>
              <span className="tag tag-violet">Featured Markets</span>
              <h2 style={{ fontSize: "clamp(1.5rem, 3vw, 2.15rem)", margin: "0.5rem 0 0" }}>
                Crops &amp; Top Mandi Opportunities
              </h2>
            </div>
            <button
              type="button"
              className="btn-shine btn-ghost"
              onClick={() => navigate(user ? "/crops" : "/login")}
            >
              {user ? "Open Crop Inventory →" : "Sign In to Manage Crops →"}
            </button>
          </div>

          <div className="showcase-deck">
            {recs.map((rec, idx) => {
              const cropMeta = crops.find((c) => c.crop_code === rec.crop_code);
              return (
                <article key={rec.crop_code} className="showcase-card">
                  <div
                    className="showcase-visual"
                    style={{ background: CROP_VISUALS[idx % CROP_VISUALS.length] }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <span className="tag tag-emerald">
                        {cropMeta?.season || "Seasonal"}
                      </span>
                      <span style={{ fontSize: "0.74rem", fontWeight: 700, color: "rgba(255,255,255,0.72)" }}>
                        {rec.crop_code}
                      </span>
                    </div>
                    <div>
                      <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#fff" }}>
                        ₹{rec.best_price_per_quintal}
                        <span style={{ fontSize: "0.78rem", fontWeight: 500, color: "rgba(255,255,255,0.75)" }}>
                          {" "}
                          / qtl
                        </span>
                      </div>
                      <div style={{ fontSize: "0.76rem", color: "rgba(255,255,255,0.75)" }}>
                        Peak rate at {rec.best_market}
                      </div>
                    </div>
                  </div>
                  <div style={{ padding: "0.85rem 0.25rem 0.2rem" }}>
                    <div style={{ fontWeight: 800, fontSize: "1.02rem" }}>{rec.crop_name}</div>
                    <div style={{ fontSize: "0.82rem", color: "var(--ink-muted)", marginTop: "0.2rem" }}>
                      {rec.state} · {cropMeta?.category || "Crop"} · {cropMeta?.duration_days || 110} days cycle
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </section>

        {/* Brandemic-Style Editorial Impact Statement */}
        <section className="editorial-statement">
          KisanKinetic was built on a simple belief: every farmer deserves{" "}
          <strong>transparent mandi pricing</strong>, live regional weather intelligence, and
          verified multi-format records — before a single quintal leaves the field.
        </section>

        {/* Interactive Stacked Paper Folder Showcase */}
        <section id="live-markets" className="folder-section paper-scope">
          <div className="folder-tabs" role="tablist">
            {[
              "01 · Live Mandi Index",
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
                      Today’s Best APMC Mandi Rates
                    </h2>
                    <p style={{ margin: "0.2rem 0 0", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>
                      Filter by crop season. Sign in to add new prices or book FIFO dispatches.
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
                          padding: "0.4rem 0.9rem",
                          fontSize: "0.78rem",
                          background: seasonFilter === s ? "var(--ink-dark)" : "#fff",
                          color: seasonFilter === s ? "#fff" : "var(--ink-dark)",
                          borderColor: "var(--border-light)",
                        }}
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                </div>

                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
                    gap: "0.85rem",
                  }}
                >
                  {filteredRecs.map((rec, idx) => (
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
                      {recs.map((r) => (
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

                <div
                  className="paper-card"
                  style={{ display: "flex", flexDirection: "column", justifyContent: "space-between" }}
                >
                  <div>
                    <span className="tag tag-amber">Dedicated Workspaces</span>
                    <h3 style={{ margin: "0.6rem 0 0.35rem" }}>
                      Ready to book a mandi dispatch or log farm yields?
                    </h3>
                    <p style={{ fontSize: "0.84rem", color: "var(--ink-dark-muted)", lineHeight: 1.6 }}>
                      Sign in as a Client to manage land parcels, log cultivations, queue dispatches,
                      and export Matplotlib &amp; Binary Struct reports.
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
                      <div style={{ fontWeight: 800 }}>
                        {w.district}, {w.state}
                      </div>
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

        {/* Platform Capabilities */}
        <section id="capabilities" style={{ margin: "3rem 0" }}>
          <span className="tag tag-emerald">Platform Architecture</span>
          <h2 style={{ fontSize: "clamp(1.5rem, 3vw, 2.15rem)", margin: "0.5rem 0 1.25rem" }}>
            Everything agricultural teams need in one unified stack.
          </h2>
          <div className="kpi-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))" }}>
            {CAPABILITIES.map((cap) => (
              <div key={cap.code} className="dark-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span className="tag tag-violet">{cap.tag}</span>
                  <span style={{ fontSize: "0.78rem", color: "var(--ink-muted)", fontWeight: 700 }}>
                    {cap.code}
                  </span>
                </div>
                <h3 style={{ margin: "0.8rem 0 0.35rem" }}>{cap.title}</h3>
                <p style={{ color: "var(--ink-muted)", fontSize: "0.86rem", margin: 0, lineHeight: 1.6 }}>
                  {cap.desc}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* Farmer & Cooperative Voices */}
        <section id="stories" style={{ margin: "3rem 0" }}>
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "flex-end", gap: "1rem", marginBottom: "1.25rem" }}>
            <div>
              <span className="tag tag-amber">Good Work · Real Impact</span>
              <h2 style={{ fontSize: "clamp(1.5rem, 3vw, 2.15rem)", margin: "0.5rem 0 0" }}>
                Trusted by progressive farmers &amp; FPO leads.
              </h2>
            </div>
            <span className="tag tag-emerald" style={{ padding: "0.45rem 0.9rem", fontSize: "0.82rem" }}>
              ★ 4.9 / 5 Field Rating
            </span>
          </div>
          <div className="kpi-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))" }}>
            {STORIES.map((s) => (
              <div key={s.author} className="dark-card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
                <p style={{ fontSize: "0.92rem", lineHeight: 1.65, color: "#f6f3fb", margin: "0 0 1rem" }}>
                  “{s.quote}”
                </p>
                <div>
                  <div style={{ fontWeight: 800, fontSize: "0.9rem" }}>{s.author}</div>
                  <div style={{ fontSize: "0.78rem", color: "var(--emerald)" }}>{s.meta}</div>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* FAQ Disclosures */}
        <section id="faq" style={{ margin: "3rem 0" }}>
          <h2 style={{ fontSize: "1.75rem", margin: "0 0 1rem" }}>Frequently Asked Questions</h2>
          <div style={{ display: "grid", gap: "0.65rem" }}>
            {faqs.map((item, idx) => (
              <div key={item.q} className="dark-card" style={{ padding: "1rem 1.25rem" }}>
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
                    fontSize: "0.96rem",
                    fontWeight: 700,
                    cursor: "pointer",
                    textAlign: "left",
                    padding: 0,
                  }}
                >
                  <span>{item.q}</span>
                  <span style={{ color: "var(--emerald)", fontSize: "1.25rem" }}>
                    {faqOpen === idx ? "−" : "+"}
                  </span>
                </button>
                {faqOpen === idx && (
                  <p style={{ color: "var(--ink-muted)", fontSize: "0.86rem", margin: "0.65rem 0 0", lineHeight: 1.6 }}>
                    {item.a}
                  </p>
                )}
              </div>
            ))}
          </div>
        </section>

        {/* Brandemic Emerald Glow Closing CTA */}
        <section className="emerald-cta">
          <h2 style={{ margin: 0, fontSize: "clamp(1.5rem, 3.2vw, 2.35rem)" }}>
            Think deeper. Harvest smarter.
          </h2>
          <p style={{ color: "#a7f3d0", maxWidth: 540, margin: "0.7rem auto 1.4rem", fontSize: "0.94rem" }}>
            Sign in to enter your private farm workspace with live weather, mandi rates, and dispatch tracking.
          </p>
          <div style={{ display: "flex", justifyContent: "center", gap: "0.75rem", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn-shine btn-emerald"
              onClick={() =>
                navigate(
                  user ? (user.role === "admin" ? "/admin" : "/dashboard") : "/login"
                )
              }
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
          <strong style={{ color: "#fff", fontSize: "0.95rem" }}>KisanKinetic · Group 6</strong>
          <p style={{ margin: "0.45rem 0 0", lineHeight: 1.6 }}>
            Smart Agriculture &amp; Crop Market Intelligence built with ReactJS, Flask, NumPy,
            Pandas, BeautifulSoup, and Matplotlib.
          </p>
        </div>
        <div>
          <strong style={{ color: "#fff" }}>Explore</strong>
          <div style={{ display: "grid", gap: "0.35rem", marginTop: "0.45rem" }}>
            <a href="#crops-showcase">Featured Crops</a>
            <a href="#live-markets">Live Mandi Rates</a>
            <a href="#capabilities">Platform Capabilities</a>
            <a href="#faq">FAQ</a>
          </div>
        </div>
        <div>
          <strong style={{ color: "#fff" }}>Agricultural Hubs</strong>
          <div style={{ display: "grid", gap: "0.35rem", marginTop: "0.45rem" }}>
            <span>Nashik, Maharashtra</span>
            <span>Ludhiana, Punjab</span>
            <span>Thanjavur, Tamil Nadu</span>
            <span>Indore, Madhya Pradesh</span>
          </div>
        </div>
        <div>
          <strong style={{ color: "#fff" }}>Portal Access</strong>
          <div style={{ marginTop: "0.5rem", display: "flex", gap: "0.55rem", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn-shine btn-violet"
              style={{ padding: "0.45rem 0.95rem", fontSize: "0.78rem" }}
              onClick={() => navigate("/login")}
            >
              Sign In
            </button>
            <button
              type="button"
              className="btn-shine btn-ghost"
              style={{ padding: "0.45rem 0.95rem", fontSize: "0.78rem" }}
              onClick={() => navigate("/register")}
            >
              Sign Up
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}
