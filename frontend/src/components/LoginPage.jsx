import React, { useState } from "react";
import { postJson } from "../api.js";

export default function LoginPage({
  initialMode = "login",
  navigate,
  onLoginSuccess,
  notify,
}) {
  const [mode, setMode] = useState(initialMode);
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [regName, setRegName] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regFarmerId, setRegFarmerId] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleLogin(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await postJson("/api/auth/login", { identifier, password });
      onLoginSuccess(res.state, res.redirect_to);
      notify(res.message || "Signed in!", "ok");
    } catch (err) {
      notify(err.message || "Invalid credentials.", "err");
    } finally {
      setBusy(false);
    }
  }

  async function handleRegister(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await postJson("/api/auth/register", {
        name: regName,
        email: regEmail,
        password: regPassword,
        farmer_id: regFarmerId,
      });
      onLoginSuccess(res.state, res.redirect_to);
      notify(res.message || "Account created!", "ok");
    } catch (err) {
      notify(err.message || "Registration failed.", "err");
    } finally {
      setBusy(false);
    }
  }

  function fillDemo(role) {
    setMode("login");
    if (role === "admin") {
      setIdentifier("admin@kisankinetic.in");
      setPassword("admin123");
    } else {
      setIdentifier("arjun.deshmukh@agri.in");
      setPassword("farmer123");
    }
  }

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <header className="kk-header">
        <div className="kk-header-inner">
          <div className="kk-brand" onClick={() => navigate("/")}>
            <span className="kk-logo">KK</span>
            <div>
              <div style={{ fontWeight: 800, fontSize: "0.95rem" }}>KisanKinetic</div>
              <div style={{ fontSize: "0.72rem", color: "var(--ink-muted)" }}>
                Secure Portal Sign-In
              </div>
            </div>
          </div>
          <button
            type="button"
            className="btn-shine btn-ghost"
            onClick={() => navigate("/")}
          >
            ← Back to Public Website
          </button>
        </div>
      </header>

      <main
        className="kk-main anim-rise"
        style={{
          flex: 1,
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(310px, 1fr))",
          gap: "1.5rem",
          alignItems: "center",
        }}
      >
        {/* Left Brandemic Dark Story + Demo Role Selector */}
        <div className="dark-card" style={{ padding: "2rem" }}>
          <span className="tag tag-emerald">Role-Based Access</span>
          <h1 style={{ fontSize: "clamp(1.7rem, 3.2vw, 2.4rem)", margin: "0.85rem 0 0.5rem" }}>
            One login. Separate Client &amp; Admin Dashboards.
          </h1>
          <p style={{ color: "var(--ink-muted)", fontSize: "0.92rem", lineHeight: 1.65 }}>
            Client accounts open your personal farming &amp; mandi workspace. Admin accounts unlock
            full system oversight, client activity monitoring, booking approvals, and storage audits.
          </p>

          <div
            style={{
              marginTop: "1.5rem",
              padding: "1rem",
              borderRadius: "16px",
              background: "rgba(255,255,255,0.03)",
              border: "1px solid var(--border-dark)",
            }}
          >
            <div style={{ fontSize: "0.75rem", fontWeight: 800, color: "var(--amber)", textTransform: "uppercase", marginBottom: "0.6rem" }}>
              Quick Demo Accounts (Click to Fill)
            </div>
            <div style={{ display: "grid", gap: "0.55rem" }}>
              <button
                type="button"
                className="btn-shine btn-ghost"
                style={{ justifyContent: "space-between", borderRadius: "12px", width: "100%" }}
                onClick={() => fillDemo("client")}
              >
                <span>Client (Farmer · FRM-1001)</span>
                <span style={{ color: "var(--emerald)", fontSize: "0.78rem" }}>
                  arjun.deshmukh@agri.in / farmer123
                </span>
              </button>
              <button
                type="button"
                className="btn-shine btn-ghost"
                style={{ justifyContent: "space-between", borderRadius: "12px", width: "100%" }}
                onClick={() => fillDemo("admin")}
              >
                <span>Admin (Full System Console)</span>
                <span style={{ color: "#c4b5fd", fontSize: "0.78rem" }}>
                  admin@kisankinetic.in / admin123
                </span>
              </button>
            </div>
          </div>
        </div>

        {/* Right #f2efe9 Paper Login / Register Card */}
        <div className="folder-body paper-scope" style={{ borderRadius: "24px", padding: "2rem" }}>
          <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1.25rem" }}>
            <button
              type="button"
              className="btn-shine"
              onClick={() => setMode("login")}
              style={{
                flex: 1,
                background: mode === "login" ? "var(--ink-dark)" : "#fff",
                color: mode === "login" ? "#fff" : "var(--ink-dark)",
                borderColor: "var(--border-light)",
              }}
            >
              Sign In
            </button>
            <button
              type="button"
              className="btn-shine"
              onClick={() => setMode("register")}
              style={{
                flex: 1,
                background: mode === "register" ? "var(--ink-dark)" : "#fff",
                color: mode === "register" ? "#fff" : "var(--ink-dark)",
                borderColor: "var(--border-light)",
              }}
            >
              Create Client Account
            </button>
          </div>

          {mode === "login" ? (
            <form onSubmit={handleLogin} className="anim-rise">
              <h2 style={{ margin: "0 0 0.35rem" }}>Sign in to KisanKinetic</h2>
              <p style={{ margin: "0 0 1.2rem", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>
                You will be routed automatically to your Client Dashboard or Admin Console.
              </p>
              <div className="field" style={{ marginBottom: "0.9rem" }}>
                <label>Email or Username</label>
                <input
                  required
                  placeholder="arjun.deshmukh@agri.in or admin"
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                />
              </div>
              <div className="field" style={{ marginBottom: "1.25rem" }}>
                <label>Password</label>
                <input
                  required
                  type="password"
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </div>
              <button
                type="submit"
                disabled={busy}
                className="btn-shine btn-violet"
                style={{ width: "100%" }}
              >
                {busy ? "Signing in..." : "Sign In →"}
              </button>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="anim-rise">
              <h2 style={{ margin: "0 0 0.35rem" }}>Create Client Account</h2>
              <p style={{ margin: "0 0 1.1rem", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>
                Register as a farmer or FPO client to access the Client Dashboard.
              </p>
              <div className="field" style={{ marginBottom: "0.85rem" }}>
                <label>Full Name</label>
                <input
                  required
                  placeholder="Ramesh Kulkarni"
                  value={regName}
                  onChange={(e) => setRegName(e.target.value)}
                />
              </div>
              <div className="field" style={{ marginBottom: "0.85rem" }}>
                <label>Email Address</label>
                <input
                  required
                  type="email"
                  placeholder="ramesh@agri.in"
                  value={regEmail}
                  onChange={(e) => setRegEmail(e.target.value)}
                />
              </div>
              <div className="field" style={{ marginBottom: "0.85rem" }}>
                <label>Optional Farmer ID (FRM-XXXX)</label>
                <input
                  placeholder="FRM-1001"
                  value={regFarmerId}
                  onChange={(e) => setRegFarmerId(e.target.value)}
                />
              </div>
              <div className="field" style={{ marginBottom: "1.2rem" }}>
                <label>Password (min 6 characters)</label>
                <input
                  required
                  minLength={6}
                  type="password"
                  placeholder="Create a password"
                  value={regPassword}
                  onChange={(e) => setRegPassword(e.target.value)}
                />
              </div>
              <button
                type="submit"
                disabled={busy}
                className="btn-shine btn-dark"
                style={{ width: "100%" }}
              >
                {busy ? "Creating account..." : "Create Client Account →"}
              </button>
            </form>
          )}
        </div>
      </main>
    </div>
  );
}
