import { useState } from "react";
import { X, Bell, ExternalLink, CheckCircle2, Mail } from "lucide-react";
import { submitSubscription, isBackendConnected } from "../lib/api";
import { eligibilityStyles } from "../lib/format";

export default function DigestModal({ digest, onClose }) {
  const [tab, setTab] = useState("daily");
  const [email, setEmail] = useState("");
  const [frequency, setFrequency] = useState("daily");
  const [indiaOnly, setIndiaOnly] = useState(false);
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");

  const current = digest?.[tab] || null;
  const backendReady = isBackendConnected();

  const handleSubscribe = async (e) => {
    e.preventDefault();
    setError("");
    if (!email.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }
    try {
      const res = await submitSubscription({
        email,
        frequency,
        india_only: indiaOnly,
        role_preferences: ["Internship", "GET", "Design & CAD"],
      });
      setStatus(res.mode);
    } catch (err) {
      setError(err.message || "Could not save preferences.");
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
    >
      <div
        className="bg-white rounded-2xl border border-slate-200 shadow-xl w-full max-w-2xl max-h-[90vh] flex flex-col overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="bg-[#0F2744] text-white px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2 font-semibold text-base">
            <Bell className="w-4 h-4 text-blue-300" />
            Opportunity Summaries &amp; Email Alerts
          </div>
          <button onClick={onClose} className="p-1.5 rounded hover:bg-white/10 cursor-pointer" aria-label="Close">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 overflow-y-auto space-y-6">
          {/* Email Signup */}
          <form onSubmit={handleSubscribe} className="bg-[#F6F8FB] border border-slate-200 rounded-xl p-4 space-y-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-[#0F2744]">
              <Mail className="w-4 h-4 text-[#2563EB]" />
              Email Alerts (Free Tier via Resend API / SMTP)
            </div>
            {status ? (
              <div className="flex items-start gap-2 text-xs text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg p-3">
                <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
                <div>
                  {status === "server"
                    ? "Subscribed! You will receive digest emails when new verified openings match."
                    : "Preference saved locally. Configure RESEND_API_KEY in GitHub Actions secrets and connect FastAPI (VITE_API_BASE_URL) to enable automated email delivery."}
                </div>
              </div>
            ) : (
              <>
                <div className="flex flex-col sm:flex-row gap-2">
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="your.email@college.edu"
                    className="flex-1 px-3 py-2 text-xs border border-slate-200 rounded-lg bg-white text-slate-900"
                  />
                  <select
                    value={frequency}
                    onChange={(e) => setFrequency(e.target.value)}
                    className="px-3 py-2 text-xs border border-slate-200 rounded-lg bg-white text-slate-800"
                  >
                    <option value="daily">Daily Summary</option>
                    <option value="weekly">Weekly Summary</option>
                  </select>
                  <button
                    type="submit"
                    className="px-4 py-2 rounded-lg text-xs font-semibold bg-[#2563EB] hover:bg-[#1D4ED8] text-white cursor-pointer"
                  >
                    Subscribe
                  </button>
                </div>
                <label className="inline-flex items-center gap-2 text-xs text-slate-600 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={indiaOnly}
                    onChange={(e) => setIndiaOnly(e.target.checked)}
                    className="rounded border-slate-300"
                  />
                  Only include India-based opportunities
                </label>
                {!backendReady && (
                  <p className="text-[11px] text-slate-500">
                    Running in zero-cost static mode. Daily &amp; weekly digests are always generated
                    below; automated email dispatch activates once Resend API credentials are added.
                  </p>
                )}
                {error && <p className="text-xs text-rose-600">{error}</p>}
              </>
            )}
          </form>

          {/* Daily / Weekly Digest Preview */}
          <div className="space-y-3">
            <div className="flex items-center justify-between border-b border-slate-200">
              <div className="flex gap-1">
                {["daily", "weekly"].map((t) => (
                  <button
                    key={t}
                    onClick={() => setTab(t)}
                    className={`px-4 py-2 text-xs font-semibold border-b-2 transition-colors cursor-pointer ${
                      tab === t
                        ? "border-[#0F2744] text-[#0F2744]"
                        : "border-transparent text-slate-500 hover:text-slate-800"
                    }`}
                  >
                    {t === "daily" ? "Daily Summary (24h)" : "Weekly Summary (7d)"}
                  </button>
                ))}
              </div>
              {current && (
                <span className="text-xs font-mono text-slate-600 tabular-nums pb-1">
                  {current.total_new} new roles
                </span>
              )}
            </div>

            {current ? (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center">
                  {[
                    ["New Roles", current.total_new],
                    ["Internships (top)", current.sample_internships],
                    ["Eligible (top)", current.sample_eligible],
                    ["India (top)", current.sample_india],
                  ].map(([k, v]) => (
                    <div key={k} className="bg-slate-50 border border-slate-200 rounded-lg py-2 px-2">
                      <div className="font-mono font-bold text-[#0F2744] text-base tabular-nums">{v}</div>
                      <div className="text-[11px] text-slate-500">{k}</div>
                    </div>
                  ))}
                </div>

                <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl overflow-hidden">
                  {current.highlights?.length ? (
                    current.highlights.map((h) => (
                      <a
                        key={h.id}
                        href={h.apply_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center justify-between gap-3 px-4 py-2.5 hover:bg-slate-50 transition-colors"
                      >
                        <div className="min-w-0">
                          <div className="text-xs font-semibold text-slate-900 truncate">{h.title}</div>
                          <div className="text-[11px] text-slate-500 truncate">
                            {h.company_name} • {h.location} • {h.job_type}
                          </div>
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${eligibilityStyles(h.eligibility_status)}`}>
                            {h.eligibility_status}
                          </span>
                          <ExternalLink className="w-3.5 h-3.5 text-slate-400" />
                        </div>
                      </a>
                    ))
                  ) : (
                    <div className="p-4 text-xs text-slate-500 text-center">
                      No new listings recorded in this window yet.
                    </div>
                  )}
                </div>
              </>
            ) : (
              <p className="text-xs text-slate-500">Digest snapshot not generated yet.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
