import React, { useState } from "react";

const MARKET_ROWS = [
  { crop: "Soybean", market: "Latur APMC", price: "₹4,950", trend: "+8.4%", width: "78%" },
  { crop: "Onion", market: "Lasalgaon", price: "₹2,740", trend: "+3.1%", width: "58%" },
  { crop: "Wheat", market: "Indore Mandi", price: "₹2,560", trend: "+1.8%", width: "46%" },
];

export function HomepageHero({ data, user, navigate, selectedRec }) {
  const production = Number(data.kpis?.total_production_kg || 0).toLocaleString();
  const markets = data.counts?.active_markets || 0;
  const price = Number(selectedRec?.best_price_per_quintal || 4950).toLocaleString("en-IN");

  return (
    <section className="field-hero anim-rise" aria-labelledby="field-hero-title">
      <div className="field-hero-copy">
        <div className="field-hero-kicker">
          <span className="field-hero-live-dot" /> FIELD TO MARKET, IN ONE CLEAR VIEW
        </div>
        <h1 id="field-hero-title">
          Every field has a <em>next move.</em>
        </h1>
        <p className="field-hero-description">
          Bring harvest, weather, and nearby mandi prices together—so your next decision starts with the full picture.
        </p>
        <div className="field-hero-actions">
          <button type="button" className="field-hero-primary" onClick={() => navigate(user ? (user.role === "admin" ? "/admin" : "/dashboard") : "/register")}>
            {user ? "Open my workspace" : "Start your farm workspace"} <span aria-hidden="true">↗</span>
          </button>
          <a className="field-hero-secondary" href="#live-markets">Explore mandi prices <span aria-hidden="true">↓</span></a>
        </div>
        <div className="field-hero-proof">
          <span className="field-hero-proof-mark" aria-hidden="true">✳</span>
          <span><strong>Field decisions, made clearer.</strong><br />Prices, conditions, and harvest records in one place.</span>
        </div>
      </div>

      <div className="field-hero-visual" aria-label="Live crop and market overview">
        <svg className="field-hero-contours" viewBox="0 0 580 480" fill="none" aria-hidden="true">
          <path d="M8 365C116 285 112 214 227 207s151 56 226 15 95-106 155-127" />
          <path d="M-7 402c120-89 129-151 238-165s150 47 226 5 98-100 152-122" />
          <path d="M10 438c131-92 134-145 246-170s153 31 225-13 99-94 157-116" />
          <path d="M51 470c114-76 137-124 230-153s157 9 223-31 100-87 146-102" />
          <path d="M3 326c99-72 119-139 227-145s146 68 221 28 92-107 153-134" />
          <path d="M91 480c83-60 136-106 213-134s156-10 222-50 100-80 134-89" />
        </svg>
        <div className="field-hero-visual-top">
          <span className="field-hero-visual-label"><span /> MARKET PULSE</span>
          <span className="field-hero-visual-time">TODAY · 9:41 AM</span>
        </div>
        <div className="field-hero-data-card">
          <div className="field-hero-card-heading">
            <div><span className="field-hero-overline">BEST NEARBY RATE</span><h2>{selectedRec?.crop_name || "Soybean"}</h2></div>
            <span className="field-hero-crop-icon" aria-hidden="true">✳</span>
          </div>
          <div className="field-hero-price">₹{price}<small> / quintal</small></div>
          <div className="field-hero-market"><span className="field-hero-market-pin" aria-hidden="true">⌖</span>{selectedRec?.best_market || "Latur APMC"}<span className="field-hero-price-trend">↗ 8.4%</span></div>
          <div className="field-hero-chart" aria-label="Rising seven-day market trend">
            <svg viewBox="0 0 470 78" preserveAspectRatio="none" aria-hidden="true">
              <defs><linearGradient id="field-chart-fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#7da95a" stopOpacity=".27"/><stop offset="1" stopColor="#7da95a" stopOpacity="0"/></linearGradient></defs>
              <path className="field-hero-chart-area" d="M0 60C30 56 37 47 65 49s40 17 72 7 37-26 69-18 41 6 68-7 44 6 69-2 48-21 68-14 39-10 59-12v75H0z" />
              <path className="field-hero-chart-line" d="M0 60C30 56 37 47 65 49s40 17 72 7 37-26 69-18 41 6 68-7 44 6 69-2 48-21 68-14 39-10 59-12" />
              <circle cx="470" cy="3" r="4" />
            </svg>
          </div>
          <div className="field-hero-chart-foot"><span>7-DAY MARKET MOVEMENT</span><span>LIVE APMC DATA</span></div>
          <div className="field-hero-divider" />
          <div className="field-hero-condition"><span className="field-hero-sun" aria-hidden="true">☀</span><span><strong>Good window to sell</strong><small>Price is trending above the weekly average</small></span><span className="field-hero-condition-arrow">↗</span></div>
        </div>
        <div className="field-hero-float field-hero-float-production"><span className="field-hero-float-icon">↗</span><span><strong>{production} kg</strong><small>harvest tracked</small></span></div>
        <div className="field-hero-float field-hero-float-network"><span className="field-hero-network-mark">{String(markets).padStart(2, "0")}</span><span><strong>markets</strong><small>in your network</small></span></div>
        <div className="field-hero-visual-caption"><span>01 — 03</span><span>FIELD INTELLIGENCE, MADE HUMAN</span></div>
      </div>
      <div className="field-hero-bottomline"><span>INSIGHT THAT MOVES WITH YOUR HARVEST</span><span><i /> WEATHER <b>·</b> SOIL <b>·</b> MARKET <b>·</b> HARVEST</span><span>KISANKINETIC <b>®</b></span></div>
    </section>
  );
}

const CONCEPTS = [
  {
    id: "field",
    number: "01",
    name: "The living field",
    mood: "Warm · confident · human",
    headline: <>Every field has a <em>next move.</em></>,
    description: "Harvest, weather, and nearby mandi prices—together, so the next decision starts with the full picture.",
    background: "concept-field",
    badge: "FIELD TO MARKET, IN ONE CLEAR VIEW",
    panel: "market-pulse",
    primary: "Start your farm workspace",
    secondary: "Explore mandi prices",
  },
  {
    id: "pulse",
    number: "02",
    name: "The mandi pulse",
    mood: "Bold · data-led · electric",
    headline: <>Sell with the <em>signal.</em></>,
    description: "A market-first landing page that turns real movement into a fast, confident choice.",
    background: "concept-pulse",
    badge: "MARKET SIGNAL · LIVE",
    panel: "market-terminal",
    primary: "See today’s best rates",
    secondary: "Build your farm profile",
  },
  {
    id: "atlas",
    number: "03",
    name: "The harvest atlas",
    mood: "Editorial · grounded · distinctive",
    headline: <>Know your land.<br /><em>Know your value.</em></>,
    description: "A field-atlas visual language that makes the land itself the hero, with market intelligence as the compass.",
    background: "concept-atlas",
    badge: "INDIA · FARM INTELLIGENCE NETWORK",
    panel: "field-atlas-panel",
    primary: "Explore the farm network",
    secondary: "View live mandis",
  },
];

export function HeroConceptGallery() {
  const [selected, setSelected] = useState("field");
  const active = CONCEPTS.find((item) => item.id === selected) || CONCEPTS[0];

  return (
    <main className="hero-gallery">
      <header className="hero-gallery-header">
        <a href="/" className="hero-gallery-brand"><span>KK</span><b>KisanKinetic</b><small>HOMEPAGE DIRECTIONS / 2026</small></a>
        <a href="/" className="hero-gallery-back">← Back to current site</a>
      </header>
      <section className="hero-gallery-intro"><span>THREE DISTINCT DIRECTIONS</span><h1>A more memorable<br />first impression.</h1><p>Each concept brings the same farm intelligence to life with a different visual point of view.</p></section>
      <nav className="hero-gallery-tabs" aria-label="Homepage design concepts">
        {CONCEPTS.map((concept) => <button type="button" key={concept.id} onClick={() => setSelected(concept.id)} className={selected === concept.id ? "is-selected" : ""}><span>{concept.number}</span><b>{concept.name}</b><small>{concept.mood}</small></button>)}
      </nav>
      <section className={`concept-preview ${active.background}`} key={active.id}>
        <div className="concept-preview-copy"><span className="concept-preview-kicker"><i />{active.badge}</span><span className="concept-preview-number">{active.number} / 03</span><h2>{active.headline}</h2><p>{active.description}</p><div className="concept-preview-actions"><span>{active.primary} <b>↗</b></span><span>{active.secondary} <b>↓</b></span></div><div className="concept-preview-footer"><span>LOCAL CONDITIONS</span><span>WEATHER · SOIL · MARKET</span></div></div>
        {active.id === "field" && <div className="concept-preview-art concept-field-art"><svg viewBox="0 0 560 490" fill="none" aria-hidden="true"><path d="M5 304c107-61 102-140 223-160s158 43 226-8 91-108 132-110M0 344c115-74 131-137 241-163s153 22 222-28 91-103 135-117M16 390c114-77 146-116 248-152s149-1 221-49 86-92 121-105M31 438c105-80 151-110 249-145s145-24 218-68 82-78 116-89"/><path d="M135 440 328 73M226 467 414 77M315 469 500 104M38 347l439 106M63 292l410 116M88 237l355 111"/></svg><div className="concept-mini-card"><small>BEST NEARBY RATE</small><h3>₹4,950<em>/qtl</em></h3><span>SOYBEAN · LATUR APMC <b>↗ 8.4%</b></span><div className="concept-mini-chart"><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/></div></div><div className="concept-mini-stamp">FIELD<br/>NO. 08</div></div>}
        {active.id === "pulse" && <div className="concept-preview-art concept-pulse-art"><div className="pulse-rings"/><div className="pulse-market-card"><div><small>BEST RATE · TODAY</small><span>SOYBEAN <b>● LIVE</b></span></div><strong>₹4,950</strong><em>per quintal · Latur APMC</em><div className="pulse-bars">{[30,45,39,58,47,74,61,82,69,100,88,110,96,124].map((h,i)=><i key={i} style={{height:h}}/>)}</div><footer><span>7 DAYS</span><span>+8.4% THIS WEEK ↗</span></footer></div><div className="pulse-ticker">NASHIK <b>·</b> LUDHIANA <b>·</b> INDORE <b>·</b> THA<span>NJAVUR</span></div></div>}
        {active.id === "atlas" && <div className="concept-preview-art concept-atlas-art"><div className="atlas-grid"/><svg className="atlas-map" viewBox="0 0 520 470" fill="none" aria-hidden="true"><path d="M47 279c19-47 74-50 103-82s51-95 103-74 46 80 103 70 80-63 123-30 12 87-25 116-51 78-111 81-71-40-123-17-121 24-149-5-43-28-24-59Z"/><path d="M67 277c22-37 67-43 94-74s53-76 92-58 45 67 97 57 78-55 111-24 9 68-24 96-45 66-95 67-66-33-112-13-105 18-132-6-48-17-31-45Z"/><path d="M87 276c27-27 58-32 82-63s50-56 81-42 46 53 91 43 75-45 98-18 7 51-24 76-38 53-79 53-63-25-102-10-89 10-117-7-48-10-30-32Z"/><path d="M178 63v328M260 39v360M342 48v335M422 91v249M64 169h410M54 250h430M94 331h346"/></svg><div className="atlas-pin atlas-pin-one">NASHIK <b>ONION</b></div><div className="atlas-pin atlas-pin-two">INDORE <b>WHEAT</b></div><div className="atlas-price-tag"><small>BEST SIGNAL</small><strong>₹4,950</strong><span>SOYBEAN · LATUR</span></div><div className="atlas-coordinate">19°59′N<br/>73°47′E</div></div>}
        <div className="concept-preview-caption"><span>KISANKINETIC®</span><span>FIELD INTELLIGENCE, MADE HUMAN</span></div>
      </section>
      <p className="hero-gallery-note"><strong>Preview only:</strong> The current homepage has not been changed. Choose the direction you like and I’ll apply it.</p>
    </main>
  );
}
