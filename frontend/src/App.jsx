import React, { useEffect, useRef, useState } from "react";
import { fetchBootstrap, fetchDispatchUpdates, postJson } from "./api.js";
import AdminDashboard from "./components/AdminDashboard.jsx";
import ClientPortal from "./components/ClientPortal.jsx";
import LoginPage from "./components/LoginPage.jsx";
import PublicHome from "./components/PublicHome.jsx";
import { HeroConceptGallery } from "./components/HeroConcepts.jsx";

export default function App({ initialState }) {
  const [data, setData] = useState(initialState);
  const [route, setRoute] = useState(
    () => window.location.pathname || initialState?.initial_path || "/"
  );
  const [toast, setToast] = useState(null);
  const [advisory, setAdvisory] = useState(null);
  const [dispatchSyncStatus, setDispatchSyncStatus] = useState("connecting");
  const notifyRef = useRef(null);

  useEffect(() => {
    const onPopState = () => {
      setRoute(window.location.pathname || "/");
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  useEffect(() => {
    if (!data) {
      fetchBootstrap(false)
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

  notifyRef.current = notify;

  useEffect(() => {
    const user = data?.user;
    const isWorkspaceRoute = route !== "/" && !["/login", "/register", "/reset-password"].includes(route);
    if (!user || !isWorkspaceRoute) return undefined;

    let disposed = false;
    let inFlight = false;
    let hasBaseline = true;
    let previousOrders = new Map(
      (data.dispatches || []).map((order) => [order.order_id, order])
    );

    async function refreshDispatches() {
      if (disposed || inFlight || document.hidden) return;
      inFlight = true;
      try {
        const updates = await fetchDispatchUpdates();
        if (disposed) return;
        setDispatchSyncStatus("connected");

        const nextOrders = new Map(
          (updates.dispatches || []).map((order) => [order.order_id, order])
        );
        const changed = nextOrders.size !== previousOrders.size || [...nextOrders].some(
          ([id, order]) => {
            const previous = previousOrders.get(id);
            return !previous || previous.status !== order.status ||
              previous.dispatched_at !== order.dispatched_at;
          }
        );

        if (hasBaseline && changed) {
          for (const [id, order] of nextOrders) {
            const previous = previousOrders.get(id);
            if (user.role === "admin" && !previous) {
              notifyRef.current?.(
                `New dispatch request ${id} from ${order.owner_name || "a client"}.`,
                "info"
              );
            } else if (
              user.role !== "admin" &&
              previous && previous.status !== "Dispatched" && order.status === "Dispatched"
            ) {
              notifyRef.current?.(
                `Dispatch ${id} has been dispatched.`,
                "ok"
              );
            }
          }

          try {
            const refreshed = await fetchBootstrap(false);
            if (!disposed) setData(refreshed);
          } catch {
            // Keep the latest lightweight dispatch snapshot; a later poll retries.
          }
        }

        previousOrders = nextOrders;
        hasBaseline = true;
      } catch {
        if (!disposed) setDispatchSyncStatus("reconnecting");
      } finally {
        inFlight = false;
      }
    }

    refreshDispatches();
    const timer = window.setInterval(refreshDispatches, 5000);
    document.addEventListener("visibilitychange", refreshDispatches);
    return () => {
      disposed = true;
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", refreshDispatches);
    };
  }, [data?.user?.user_id, data?.user?.role, route]);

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

  function handleLoginSuccess(nextState, redirectTo) {
    setData(nextState);
    window.history.pushState({}, "", redirectTo);
    setRoute(redirectTo);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function handleLogout() {
    try {
      const res = await postJson("/api/auth/logout", {});
      setData(res.state);
      window.history.pushState({}, "", "/");
      setRoute("/");
      notify(res.message || "Signed out.", "ok");
    } catch (err) {
      notify(err.message || "Sign out failed.", "err");
    }
  }

  const isHeroDesignPreview = import.meta.env.DEV && route === "/hero-designs";

  if (!data && !isHeroDesignPreview) {
    return (
      <div style={{ padding: "3rem", textAlign: "center", color: "var(--ink-muted)" }}>
        Loading Smart Agriculture Intelligence...
      </div>
    );
  }

  const user = data?.user;
  const isLoginRoute = ["/login", "/register", "/reset-password"].includes(route);
  const isAdminRoute = route.startsWith("/admin");
  const isPublicHome = route === "/";

  let view = null;
  if (isHeroDesignPreview) {
    view = <HeroConceptGallery />;
  } else if (isPublicHome) {
    view = (
      <PublicHome
        data={data}
        navigate={navigate}
        onLogout={handleLogout}
        onOpenAdvisory={setAdvisory}
      />
    );
  } else if ((isLoginRoute && !user) || route === "/reset-password") {
    view = (
      <LoginPage
        initialMode={route === "/register" ? "register" : route === "/reset-password" ? "reset" : "login"}
        navigate={navigate}
        onLoginSuccess={handleLoginSuccess}
        notify={notify}
      />
    );
  } else if (!user) {
    view = (
      <LoginPage
        initialMode="login"
        navigate={navigate}
        onLoginSuccess={handleLoginSuccess}
        notify={notify}
      />
    );
  } else if (isAdminRoute) {
    if (user.role === "admin") {
      view = (
        <AdminDashboard
          data={data}
          dispatchSyncStatus={dispatchSyncStatus}
          navigate={navigate}
          onStateUpdate={setData}
          notify={notify}
          onLogout={handleLogout}
        />
      );
    } else {
      view = (
        <ClientPortal
          data={data}
          dispatchSyncStatus={dispatchSyncStatus}
          route="/dashboard"
          navigate={navigate}
          onStateUpdate={setData}
          notify={notify}
          onOpenAdvisory={setAdvisory}
          onLogout={handleLogout}
        />
      );
    }
  } else {
    const clientRoute = isLoginRoute ? "/dashboard" : route;
    view = (
      <ClientPortal
        data={data}
        dispatchSyncStatus={dispatchSyncStatus}
        route={clientRoute}
        navigate={navigate}
        onStateUpdate={setData}
        notify={notify}
        onOpenAdvisory={setAdvisory}
        onLogout={handleLogout}
      />
    );
  }

  return (
    <>
      {view}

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
          className={`toast-banner anim-rise ${
            toast.kind === "err" ? "toast-err" : toast.kind === "info" ? "toast-info" : "toast-ok"
          }`}
          role="status"
        >
          <span>{toast.text}</span>
        </div>
      )}
    </>
  );
}
