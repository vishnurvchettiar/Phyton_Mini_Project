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
  const [resetEmail, setResetEmail] = useState("");
  const [resetPassword, setResetPassword] = useState("");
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

  async function handlePasswordResetRequest(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await postJson("/api/auth/request-password-reset", { email: resetEmail });
      notify(res.message, "ok");
    } catch (err) {
      notify(err.message || "Unable to request a reset.", "err");
    } finally {
      setBusy(false);
    }
  }

  async function handlePasswordReset(e) {
    e.preventDefault();
    const token = new URLSearchParams(window.location.hash.slice(1)).get("token") || "";
    setBusy(true);
    try {
      const res = await postJson("/api/auth/reset-password", { token, password: resetPassword });
      window.history.replaceState({}, "", "/login");
      setMode("login");
      notify(res.message, "ok");
    } catch (err) {
      notify(err.message || "Password reset failed.", "err");
    } finally {
      setBusy(false);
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
        {/* Separate, account-controlled workspaces */}
        <div className="dark-card" style={{ padding: "2rem" }}>
          <span className="tag tag-emerald">Role-Based Access</span>
          <h1 style={{ fontSize: "clamp(1.7rem, 3.2vw, 2.4rem)", margin: "0.85rem 0 0.5rem" }}>Your farm, in focus.</h1>
          <p style={{ color: "var(--ink-muted)", fontSize: "0.92rem", lineHeight: 1.65 }}>
            Sign in to manage your farm, track harvests, compare mandi rates, and follow dispatch requests from booking through shipment.
          </p>
          <div className="login-assurances">
            <div><span>01</span><div><strong>Private by account</strong><small>Your farm records stay in your workspace.</small></div></div>
            <div><span>02</span><div><strong>Clear dispatch status</strong><small>See when a request is awaiting review or shipped.</small></div></div>
            <div><span>03</span><div><strong>Market-ready insights</strong><small>Plan around local conditions and mandi rates.</small></div></div>
          </div>
        </div>

        {/* Right #f2efe9 Paper Login / Register Card */}
        <div className="folder-body paper-scope" style={{ borderRadius: "24px", padding: "2rem" }}>
          {["login", "register"].includes(mode) && <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1.25rem" }}>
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
          </div>}

          {mode === "login" ? (
            <form onSubmit={handleLogin} className="anim-rise">
              <h2 style={{ margin: "0 0 0.35rem" }}>Sign in to KisanKinetic</h2>
              <p style={{ margin: "0 0 1.2rem", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>
                Sign in with the account provided by your organization.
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
              <button type="button" onClick={() => { setResetEmail(identifier.includes("@") ? identifier : ""); setMode("forgot"); }} style={{ border: 0, background: "transparent", color: "var(--ink-dark-muted)", padding: "0 0 1rem", cursor: "pointer" }}>
                Forgot password?
              </button>
              <button
                type="submit"
                disabled={busy}
                className="btn-shine btn-violet"
                style={{ width: "100%" }}
              >
                {busy ? "Signing in..." : "Sign In →"}
              </button>
            </form>
          ) : mode === "register" ? (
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
          ) : mode === "forgot" ? (
            <form onSubmit={handlePasswordResetRequest} className="anim-rise">
              <h2 style={{ margin: "0 0 0.35rem" }}>Reset your password</h2>
              <p style={{ margin: "0 0 1.1rem", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>If an account exists for that email, we’ll send a one-time reset link.</p>
              <div className="field" style={{ marginBottom: "1.2rem" }}>
                <label>Email Address</label>
                <input required type="email" autoComplete="email" value={resetEmail} onChange={(e) => setResetEmail(e.target.value)} />
              </div>
              <button type="submit" disabled={busy} className="btn-shine btn-dark" style={{ width: "100%" }}>{busy ? "Sending..." : "Send Reset Link"}</button>
              <button type="button" onClick={() => setMode("login")} style={{ marginTop: "1rem", border: 0, background: "transparent", cursor: "pointer" }}>Back to sign in</button>
            </form>
          ) : (
            <form onSubmit={handlePasswordReset} className="anim-rise">
              <h2 style={{ margin: "0 0 0.35rem" }}>Choose a new password</h2>
              <p style={{ margin: "0 0 1.1rem", fontSize: "0.84rem", color: "var(--ink-dark-muted)" }}>Use at least 12 characters. Reset links expire after 30 minutes and can only be used once.</p>
              <div className="field" style={{ marginBottom: "1.2rem" }}>
                <label>New Password</label>
                <input required minLength={12} maxLength={1024} autoComplete="new-password" type="password" value={resetPassword} onChange={(e) => setResetPassword(e.target.value)} />
              </div>
              <button type="submit" disabled={busy} className="btn-shine btn-dark" style={{ width: "100%" }}>{busy ? "Updating..." : "Update Password"}</button>
              <button type="button" onClick={() => setMode("forgot")} style={{ marginTop: "1rem", border: 0, background: "transparent", cursor: "pointer" }}>Request a fresh reset link</button>
            </form>
          )}
        </div>
      </main>
    </div>
  );
}
