import { useState } from "react";
import { X, Flag, CheckCircle2 } from "lucide-react";
import { submitReport } from "../lib/api";

const REASONS = [
  "Expired or link returns 404",
  "Not a Mechanical Engineering role",
  "Incorrect eligibility classification",
  "Requires more experience than shown",
  "Duplicate listing",
  "Other inaccuracy",
];

export default function ReportModal({ job, onClose }) {
  const [reason, setReason] = useState(REASONS[0]);
  const [details, setDetails] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(null);
  const [error, setError] = useState("");

  if (!job) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const res = await submitReport({ job_id: job.id, reason, details });
      setDone(res.mode);
    } catch (err) {
      setError(err.message || "Could not submit report.");
    } finally {
      setSubmitting(false);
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
        className="bg-white rounded-2xl border border-slate-200 shadow-xl w-full max-w-md overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="bg-[#0F2744] text-white px-5 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <Flag className="w-4 h-4 text-blue-300" />
            Report Incorrect Listing
          </div>
          <button onClick={onClose} className="p-1 rounded hover:bg-white/10 cursor-pointer" aria-label="Close">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5">
          {done ? (
            <div className="text-center py-4 space-y-3">
              <CheckCircle2 className="w-10 h-10 text-emerald-600 mx-auto" />
              <h3 className="font-semibold text-slate-900">Report recorded</h3>
              <p className="text-xs text-slate-600">
                {done === "server"
                  ? "Thank you. Our maintainers received your report and will verify this listing."
                  : "Report saved locally in this browser. Connect the optional FastAPI backend (VITE_API_BASE_URL) to persist reports centrally."}
              </p>
              <button
                onClick={onClose}
                className="px-4 py-2 rounded-lg text-xs font-semibold bg-[#0F2744] text-white cursor-pointer"
              >
                Done
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="text-xs bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="font-semibold text-[#0F2744]">{job.company_name}</div>
                <div className="text-slate-700 mt-0.5">{job.title}</div>
              </div>

              <label className="block space-y-1">
                <span className="text-xs font-medium text-slate-700">Issue</span>
                <select
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-200 rounded-lg bg-white text-slate-900"
                >
                  {REASONS.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block space-y-1">
                <span className="text-xs font-medium text-slate-700">Additional Details (optional)</span>
                <textarea
                  rows={3}
                  value={details}
                  onChange={(e) => setDetails(e.target.value)}
                  placeholder="Share what is incorrect (e.g., actual experience requirement or closed message)..."
                  className="w-full px-3 py-2 text-xs border border-slate-200 rounded-lg bg-white text-slate-900"
                />
              </label>

              {error && <p className="text-xs text-rose-600">{error}</p>}

              <div className="flex justify-end gap-2 pt-1">
                <button
                  type="button"
                  onClick={onClose}
                  className="px-3.5 py-2 rounded-lg text-xs font-medium border border-slate-200 text-slate-700 hover:bg-slate-50 cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg text-xs font-semibold bg-[#0F2744] hover:bg-[#1D4372] text-white cursor-pointer disabled:opacity-60"
                >
                  {submitting ? "Submitting..." : "Submit Report"}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
