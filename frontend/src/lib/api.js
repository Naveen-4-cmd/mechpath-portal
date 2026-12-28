/**
 * Dual-mode data client:
 * - Reads static hourly-synced JSON from ./data/*.json (zero cost, works on
 *   Vercel, Netlify, and GitHub Pages with instant load times).
 * - Automatically posts reports & email alert signups to the FastAPI backend
 *   when VITE_API_BASE_URL is configured, or falls back gracefully to local
 *   queueing with a clear status message so static deployments never error out.
 */

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export async function fetchPortalData() {
  const base = "./data";
  const cacheBust = `?v=${Math.floor(Date.now() / 300000)}`; // 5-min cache window

  const [jobsRes, companiesRes, metaRes, digestRes] = await Promise.all([
    fetch(`${base}/jobs.json${cacheBust}`),
    fetch(`${base}/companies.json${cacheBust}`),
    fetch(`${base}/meta.json${cacheBust}`),
    fetch(`${base}/digest.json${cacheBust}`).catch(() => null),
  ]);

  if (!jobsRes.ok || !companiesRes.ok || !metaRes.ok) {
    throw new Error("Could not load portal database snapshots.");
  }

  const [jobs, companies, meta] = await Promise.all([
    jobsRes.json(),
    companiesRes.json(),
    metaRes.json(),
  ]);
  const digest = digestRes && digestRes.ok ? await digestRes.json() : null;

  return { jobs, companies, meta, digest };
}

export async function submitReport({ job_id, reason, details }) {
  if (API_BASE) {
    const res = await fetch(`${API_BASE}/api/reports`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_id, reason, details }),
    });
    if (!res.ok) throw new Error("Server rejected report.");
    return { mode: "server", data: await res.json() };
  }

  // Persist locally in static hosting mode and expose copyable payload
  const existing = JSON.parse(localStorage.getItem("mechpath_reports") || "[]");
  const entry = { job_id, reason, details, created_at: new Date().toISOString() };
  existing.unshift(entry);
  localStorage.setItem("mechpath_reports", JSON.stringify(existing.slice(0, 50)));
  return { mode: "local", data: entry };
}

export async function submitSubscription({ email, frequency, india_only, role_preferences }) {
  if (API_BASE) {
    const res = await fetch(`${API_BASE}/api/subscriptions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, frequency, india_only, role_preferences }),
    });
    if (!res.ok) throw new Error("Could not save subscription.");
    return { mode: "server", data: await res.json() };
  }

  const saved = { email, frequency, india_only, role_preferences, saved_at: new Date().toISOString() };
  localStorage.setItem("mechpath_subscription", JSON.stringify(saved));
  return { mode: "local", data: saved };
}

export function isBackendConnected() {
  return Boolean(API_BASE);
}
