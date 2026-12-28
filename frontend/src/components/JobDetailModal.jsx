import { X, ExternalLink, Globe, CheckCircle2, HelpCircle, Flag, Share2, Bookmark, BookmarkCheck } from "lucide-react";
import { eligibilityStyles, formatDate, formatDateTime } from "../lib/format";

export default function JobDetailModal({ job, isSaved, onToggleSave, onClose, onReport, onShare }) {
  if (!job) return null;

  const facts = [
    ["Company", job.company_name],
    ["Industry", job.industry],
    ["Job Type", job.job_type],
    ["Role Category", job.normalized_role],
    ["Location", job.location],
    ["Region", job.is_india ? "India" : "International"],
    ["Work Mode", job.work_mode || "Not specified"],
    ["Experience Requirement", job.experience_level || "Not specified"],
    ["Eligible Graduation Years", job.graduation_years?.length ? job.graduation_years.join(", ") : "Not specified"],
    ["Required Degree", job.degree_requirement || "Not specified"],
    ["Required Branch", job.branch_requirement || "Not specified"],
    ["Minimum CGPA / %", job.min_cgpa_or_pct || "Not specified"],
    ["Backlog Policy", job.backlog_restriction || "Not specified"],
    ["Internship Duration", job.internship_duration || "Not specified"],
    ["Expected Joining", job.expected_joining_date || "Not specified"],
    ["Application Deadline", job.application_deadline ? formatDate(job.application_deadline) : "Not specified"],
    ["Date Discovered", formatDateTime(job.discovered_at)],
    ["Last Verified", job.last_verified_at ? formatDateTime(job.last_verified_at) : "Pending verification"],
  ];

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-[1px] flex items-center justify-center p-4"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-labelledby="job-modal-title"
    >
      <div
        className="bg-white rounded-2xl border border-slate-200 shadow-xl w-full max-w-2xl max-h-[90vh] flex flex-col overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="bg-[#0F2744] text-white px-6 py-4 flex items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="text-xs font-medium text-blue-200">{job.company_name} • {job.industry}</div>
            <h2 id="job-modal-title" className="text-lg font-semibold leading-snug mt-0.5">
              {job.title}
            </h2>
            <div className="flex flex-wrap items-center gap-2 mt-2">
              <span className={`px-2 py-0.5 rounded text-[11px] font-semibold border ${eligibilityStyles(job.eligibility_status)}`}>
                {job.eligibility_status}
              </span>
              {job.is_verified && job.status === "active" ? (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-emerald-500/20 text-emerald-100 border border-emerald-400/30">
                  <CheckCircle2 className="w-3 h-3" /> Link Verified (HTTP {job.http_status})
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-white/10 text-blue-100 border border-white/20">
                  <HelpCircle className="w-3 h-3" /> Status: {job.status}
                </span>
              )}
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-blue-100 hover:bg-white/10 hover:text-white cursor-pointer"
            aria-label="Close modal"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-6 overflow-y-auto space-y-5 text-sm">
          {/* Eligibility Reasoning */}
          {job.eligibility_reasons?.length > 0 && (
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-[#0F2744] mb-1.5">
                Eligibility Assessment Basis
              </h3>
              <ul className="list-disc pl-5 space-y-1 text-xs text-slate-700">
                {job.eligibility_reasons.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
              <p className="text-[11px] text-slate-500 mt-2">
                Only fields explicitly stated in the official posting are populated. Missing fields
                are shown as “Not specified” rather than estimated.
              </p>
            </div>
          )}

          {/* Structured Fact Sheet */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2.5">
              Verified Listing Details
            </h3>
            <dl className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {facts.map(([k, v]) => (
                <div key={k} className="bg-slate-50/70 border border-slate-100 rounded-lg px-3 py-2">
                  <dt className="text-[11px] text-slate-500">{k}</dt>
                  <dd className={`text-xs font-medium mt-0.5 ${v === "Not specified" ? "text-slate-400 italic" : "text-slate-900"}`}>
                    {v}
                  </dd>
                </div>
              ))}
            </dl>
          </div>

          {/* Summary */}
          {job.summary && (
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">
                Posting Summary
              </h3>
              <p className="text-xs leading-relaxed text-slate-700 whitespace-pre-line">{job.summary}</p>
            </div>
          )}

          {/* Source Transparency */}
          <div className="text-[11px] text-slate-500 bg-[#EFF6FF]/60 border border-[#DBEAFE] rounded-lg px-3 py-2 flex flex-wrap items-center justify-between gap-2">
            <span>
              Discovery feed: <strong className="text-[#0F2744] font-mono">{job.source_type}</strong>
            </span>
            <a
              href={job.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-[#2563EB] hover:underline font-medium"
            >
              <Globe className="w-3.5 h-3.5" /> Original Job Source
            </a>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 bg-slate-50 border-t border-slate-200 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <button
              onClick={() => onToggleSave(job.id)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-slate-200 bg-white text-slate-700 hover:bg-slate-100 cursor-pointer"
            >
              {isSaved ? <BookmarkCheck className="w-3.5 h-3.5 text-[#2563EB]" /> : <Bookmark className="w-3.5 h-3.5" />}
              {isSaved ? "Saved" : "Save"}
            </button>
            <button
              onClick={() => onShare(job)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-slate-200 bg-white text-slate-700 hover:bg-slate-100 cursor-pointer"
            >
              <Share2 className="w-3.5 h-3.5" /> Share
            </button>
            <button
              onClick={() => {
                onClose();
                onReport(job);
              }}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-slate-200 bg-white text-rose-700 hover:bg-rose-50 cursor-pointer"
            >
              <Flag className="w-3.5 h-3.5" /> Report
            </button>
          </div>

          <a
            href={job.apply_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-lg text-xs font-semibold bg-[#0F2744] hover:bg-[#1D4372] text-white transition-colors"
          >
            Apply on Official Site
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </div>
    </div>
  );
}
