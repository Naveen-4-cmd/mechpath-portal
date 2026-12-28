import { useState } from "react";
import {
  MapPin,
  Briefcase,
  GraduationCap,
  Calendar,
  ExternalLink,
  Bookmark,
  BookmarkCheck,
  Share2,
  Flag,
  CheckCircle2,
  HelpCircle,
  Clock,
  Globe,
  Info,
} from "lucide-react";
import {
  eligibilityStyles,
  formatDate,
  getInitials,
  isClosingSoon,
  timeAgo,
} from "../lib/format";

export default function JobCard({
  job,
  isSaved,
  onToggleSave,
  onOpenDetails,
  onReport,
  onShare,
}) {
  const [logoFailed, setLogoFailed] = useState(false);
  const expired = job.status === "expired";
  const closing = !expired && isClosingSoon(job.application_deadline);

  return (
    <article
      className={`bg-white border rounded-xl p-5 flex flex-col justify-between gap-4 transition-colors shadow-[0_1px_2px_rgba(15,23,42,0.03)] ${
        expired
          ? "border-slate-200 opacity-75"
          : "border-slate-200 hover:border-[#2563EB]/40"
      }`}
    >
      <div className="space-y-3">
        {/* Header: Logo + Company + Badges */}
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-10 h-10 rounded-lg border border-slate-200 bg-slate-50 flex items-center justify-center overflow-hidden shrink-0">
              {job.company_logo_url && !logoFailed ? (
                <img
                  src={job.company_logo_url}
                  alt={`${job.company_name} logo`}
                  className="w-7 h-7 object-contain"
                  loading="lazy"
                  onError={() => setLogoFailed(true)}
                />
              ) : (
                <span className="text-xs font-bold text-[#0F2744] tracking-tight">
                  {getInitials(job.company_name)}
                </span>
              )}
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-1.5 flex-wrap">
                <span className="text-xs font-semibold text-[#1D4372] truncate">
                  {job.company_name}
                </span>
                <span className="text-[11px] text-slate-400">•</span>
                <span className="text-[11px] text-slate-500 truncate">{job.industry}</span>
              </div>
              <button
                onClick={() => onOpenDetails(job)}
                className="text-left text-[15px] font-semibold text-[#0F172A] hover:text-[#2563EB] leading-snug mt-0.5 line-clamp-2 cursor-pointer"
              >
                {job.title}
              </button>
            </div>
          </div>

          <button
            onClick={() => onToggleSave(job.id)}
            aria-label={isSaved ? "Remove bookmark" : "Save job"}
            className={`p-1.5 rounded-lg border transition-colors shrink-0 cursor-pointer ${
              isSaved
                ? "bg-[#EFF6FF] border-[#BFDBFE] text-[#2563EB]"
                : "bg-white border-slate-200 text-slate-400 hover:text-[#0F2744] hover:border-slate-300"
            }`}
          >
            {isSaved ? <BookmarkCheck className="w-4 h-4" /> : <Bookmark className="w-4 h-4" />}
          </button>
        </div>

        {/* Status & Eligibility Badges */}
        <div className="flex flex-wrap items-center gap-1.5">
          <span
            className={`inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-semibold border ${eligibilityStyles(
              job.eligibility_status
            )}`}
          >
            {job.eligibility_status}
          </span>

          <span className="inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-medium bg-[#EFF6FF] text-[#1E40AF] border border-[#DBEAFE]">
            {job.job_type}
          </span>

          {job.is_new && !expired && (
            <span className="inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-semibold bg-sky-600 text-white">
              New
            </span>
          )}

          {expired && (
            <span className="inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-semibold bg-rose-700 text-white">
              Expired
            </span>
          )}

          {closing && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-semibold bg-amber-100 text-amber-900 border border-amber-300">
              <Clock className="w-3 h-3" />
              Closing soon
            </span>
          )}

          {job.is_verified && !expired ? (
            <span
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200"
              title={`HTTP ${job.http_status || 200} verified`}
            >
              <CheckCircle2 className="w-3 h-3" />
              Verified
            </span>
          ) : !expired ? (
            <span
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-slate-100 text-slate-600 border border-slate-200"
              title="Link could not be confirmed automatically (may block automated HEAD requests)"
            >
              <HelpCircle className="w-3 h-3" />
              Unverified
            </span>
          ) : null}
        </div>

        {/* Structured Details Grid */}
        <dl className="grid grid-cols-1 sm:grid-cols-2 gap-x-3 gap-y-1.5 text-xs text-slate-600 pt-1">
          <div className="flex items-center gap-1.5 min-w-0">
            <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <span className="truncate" title={job.location}>
              {job.location}
            </span>
          </div>

          <div className="flex items-center gap-1.5 min-w-0">
            <Briefcase className="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <span className="truncate">
              Exp: <strong className="font-medium text-slate-800">{job.experience_level || "Not specified"}</strong>
            </span>
          </div>

          <div className="flex items-center gap-1.5 min-w-0">
            <GraduationCap className="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <span className="truncate">
              {job.graduation_years?.length > 0
                ? `Batch ${job.graduation_years.join(", ")}`
                : job.degree_requirement || "Grad year not specified"}
            </span>
          </div>

          <div className="flex items-center gap-1.5 min-w-0">
            <Calendar className="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <span className="truncate">
              Deadline:{" "}
              <strong className="font-medium text-slate-800">
                {job.application_deadline ? formatDate(job.application_deadline) : "Not specified"}
              </strong>
            </span>
          </div>
        </dl>

        {/* Degree/Branch microline if present */}
        {(job.degree_requirement || job.branch_requirement) && (
          <div className="text-[11px] text-slate-500 bg-slate-50 border border-slate-100 rounded-md px-2.5 py-1.5 truncate">
            {job.degree_requirement ? `Degree: ${job.degree_requirement}` : ""}
            {job.degree_requirement && job.branch_requirement ? "  •  " : ""}
            {job.branch_requirement ? `Branch: ${job.branch_requirement}` : ""}
          </div>
        )}
      </div>

      {/* Footer: Timestamps + Source + Actions + Apply CTA */}
      <div className="pt-3 border-t border-slate-100 space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500 font-mono">
          <span>Found {timeAgo(job.discovered_at)}</span>
          <span>
            {job.last_verified_at ? `Verified ${timeAgo(job.last_verified_at)}` : "Pending check"}
          </span>
        </div>

        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1">
            <button
              onClick={() => onOpenDetails(job)}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-600 hover:text-[#0F2744] hover:bg-slate-100 cursor-pointer"
              title="View full eligibility & verification details"
            >
              <Info className="w-3.5 h-3.5" />
              Details
            </button>
            <a
              href={job.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="p-1.5 rounded-lg text-slate-400 hover:text-[#0F2744] hover:bg-slate-100"
              title="Original job source page"
              aria-label="Original source"
            >
              <Globe className="w-3.5 h-3.5" />
            </a>
            <button
              onClick={() => onShare(job)}
              className="p-1.5 rounded-lg text-slate-400 hover:text-[#0F2744] hover:bg-slate-100 cursor-pointer"
              title="Share job listing"
              aria-label="Share"
            >
              <Share2 className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => onReport(job)}
              className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 cursor-pointer"
              title="Report incorrect listing"
              aria-label="Report"
            >
              <Flag className="w-3.5 h-3.5" />
            </button>
          </div>

          <a
            href={job.apply_url}
            target="_blank"
            rel="noopener noreferrer"
            className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold transition-colors shrink-0 ${
              expired
                ? "bg-slate-200 text-slate-600 pointer-events-none"
                : "bg-[#0F2744] hover:bg-[#1D4372] text-white"
            }`}
          >
            {expired ? "Closed" : "Apply"}
            {!expired && <ExternalLink className="w-3.5 h-3.5" />}
          </a>
        </div>
      </div>
    </article>
  );
}
