import React, { useEffect, useState } from "react";
import { fetchBootstrap } from "./api.js";
import AdminDashboard from "./components/AdminDashboard.jsx";
import ClientPortal from "./components/ClientPortal.jsx";

export default function App({ initialState }) {
  const [data, setData] = useState(initialState);
  const [route, setRoute] = useState(
    () => window.location.pathname || initialState?.initial_path || "/"
  );
  const [toast, setToast] = useState(null);
  const [advisory, setAdvisory] = useState(null);

  useEffect(() => {
    const onPopState = () => {
      setRoute(window.location.pathname || "/");
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  useEffect(() => {
    if (!data) {
      fetchBootstrap(true)
        .then(setData)
        .catch(() => {});
    }
  }, [data]);

  function notify(text, kind = "ok") {
    setToast({ text, kind });
    setTimeout(() => {
      setToast((cur) => (cur?.text === text ? null : cur));
    }, 3200);
  }

  function navigate(nextPath) {
    if (nextPath !== route) {
      window.history.pushState({}, "", nextPath);
      setRoute(nextPath);
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
    if (nextPath.startsWith("/reports") || nextPath === "/admin") {
      fetchBootstrap(true)
        .then(setData)
        .catch(() => {});
    }
  }

  if (!data) {
    return (
      <div style={{ padding: "3rem", textAlign: "center", color: "var(--ink-muted)" }}>
        Loading Smart Agriculture Intelligence...
      </div>
    );
  }

  const isAdmin = route.startsWith("/admin");

  return (
    <>
      {isAdmin ? (
        <AdminDashboard
          data={data}
          navigate={navigate}
          onStateUpdate={setData}
          notify={notify}
        />
      ) : (
        <ClientPortal
          data={data}
          route={route}
          navigate={navigate}
          onStateUpdate={setData}
          notify={notify}
          onOpenAdvisory={setAdvisory}
        />
      )}

      {advisory && (
        <div className="modal-overlay" onClick={() => setAdvisory(null)}>
          <div className="modal-card anim-rise" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
              <span className="tag tag-amber">{advisory.season}</span>
              <button
                type="button"
                onClick={() => setAdvisory(null)}
                style={{
                  border: "none",
                  background: "transparent",
                  fontSize: "1.35rem",
                  cursor: "pointer",
                  color: "var(--ink-dark)",
                }}
                aria-label="Close advisory"
              >
                &times;
              </button>
            </div>
            <h2 style={{ margin: "0 0 0.5rem" }}>{advisory.title}</h2>
            <p style={{ color: "var(--ink-dark-muted)", margin: "0 0 1.25rem", lineHeight: 1.65 }}>
              {advisory.summary}
            </p>
            <button
              type="button"
              className="btn-shine btn-dark"
              onClick={() => setAdvisory(null)}
            >
              Close Advisory
            </button>
          </div>
        </div>
      )}

      {toast && (
        <div
          className={`toast-banner anim-rise ${toast.kind === "err" ? "toast-err" : "toast-ok"}`}
          role="status"
        >
          <span>{toast.text}</span>
        </div>
      )}
    </>
  );
}
