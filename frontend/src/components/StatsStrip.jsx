import {
  Briefcase,
  Sparkles,
  GraduationCap,
  Building2,
  Clock,
  CalendarClock,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
} from "lucide-react";
import { formatDateTime, timeAgo, timeUntil } from "../lib/format";

export default function StatsStrip({ meta, onQuickFilter }) {
  if (!meta) return null;

  const isFailed = meta.last_run_status === "failed";
  const isPartial = meta.last_run_status === "partial_success";

  const cards = [
    {
      label: "Total Opportunities",
      value: meta.total_opportunities ?? 0,
      sub: `${meta.eligible_count ?? 0} marked Eligible`,
      icon: Briefcase,
      onClick: () => onQuickFilter("all"),
    },
    {
      label: "Newly Added (48h)",
      value: meta.newly_added ?? 0,
      sub: `${meta.india_count ?? 0} in India`,
      icon: Sparkles,
      onClick: () => onQuickFilter("latest"),
    },
    {
      label: "Internships & Co-op",
      value: meta.internships ?? 0,
      sub: "Final-year friendly",
      icon: GraduationCap,
      onClick: () => onQuickFilter("internships"),
    },
    {
      label: "Full-Time Openings",
      value: meta.full_time ?? 0,
      sub: "Entry & core engineering",
      icon: Building2,
      onClick: () => onQuickFilter("fulltime"),
    },
    {
      label: "GET & Apprentice",
      value: meta.get_openings ?? 0,
      sub: "Trainee pathways",
      icon: CheckCircle2,
      onClick: () => onQuickFilter("get"),
    },
    {
      label: "Closing Soon (14d)",
      value: meta.closing_soon ?? 0,
      sub: "Explicit deadlines only",
      icon: Clock,
      onClick: () => onQuickFilter("closing"),
    },
  ];

  return (
    <section className="space-y-4">
      {/* Honest Sync Status Banner */}
      {isFailed && (
        <div className="bg-rose-50 border border-rose-200 text-rose-900 rounded-xl px-4 py-3 flex items-start gap-3 text-sm">
          <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold">Latest scheduled discovery run failed.</p>
            <p className="text-rose-800/90 text-xs mt-0.5">
              Showing data from the last successful update (
              {formatDateTime(meta.last_successful_update)}). Failed attempts are never counted as
              fresh updates.
            </p>
          </div>
        </div>
      )}

      {/* 6 Primary Numeric KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <button
              key={c.label}
              onClick={c.onClick}
              className="text-left bg-white border border-slate-200 hover:border-[#2563EB]/50 rounded-xl p-4 transition-colors cursor-pointer group shadow-[0_1px_2px_rgba(15,23,42,0.03)]"
            >
              <div className="flex items-start justify-between gap-2 mb-2">
                <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wide leading-tight">
                  {c.label}
                </span>
                <Icon className="w-4 h-4 text-[#1D4372] group-hover:text-[#2563EB] shrink-0 mt-0.5" />
              </div>
              <div className="text-2xl font-bold text-[#0F2744] font-mono tabular-nums">
                {c.value.toLocaleString()}
              </div>
              <div className="text-[11px] text-slate-500 mt-1 truncate">{c.sub}</div>
            </button>
          );
        })}
      </div>

      {/* Sync Timing Row (Last successful DB update + Next scheduled search) */}
      <div className="bg-white border border-slate-200 rounded-xl px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs text-slate-600">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-1.5">
          <div className="flex items-center gap-1.5">
            <RefreshCw className="w-3.5 h-3.5 text-emerald-600" />
            <span className="font-medium text-slate-800">Last successful update:</span>
            <span className="font-mono text-slate-700" title={meta.last_successful_update || ""}>
              {meta.last_successful_update
                ? `${formatDateTime(meta.last_successful_update)} (${timeAgo(meta.last_successful_update)})`
                : "Not synced yet"}
            </span>
          </div>
          {isPartial && (
            <span className="px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-amber-800 font-medium">
              Partial run ({meta.last_run_details?.sources_succeeded}/
              {meta.last_run_details?.sources_attempted} sources OK)
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <CalendarClock className="w-3.5 h-3.5 text-[#2563EB]" />
          <span className="font-medium text-slate-800">Next scheduled search:</span>
          <span className="font-mono text-[#0F2744] font-medium">
            {timeUntil(meta.next_scheduled_search)} (hourly UTC)
          </span>
        </div>
      </div>
    </section>
  );
}
