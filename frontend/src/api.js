export async function postJson(url, payload = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok || data.ok === false) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

export async function fetchBootstrap(withCharts = false) {
  const res = await fetch(`/api/bootstrap${withCharts ? "?charts=1" : ""}`);
  if (!res.ok) {
    throw new Error(`Failed to load portal data (${res.status})`);
  }
  return res.json();
}

export async function fetchDispatchUpdates() {
  const res = await fetch("/api/dispatch-updates", { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`Failed to load dispatch updates (${res.status})`);
  }
  return res.json();
}
