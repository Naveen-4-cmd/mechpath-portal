import { ExternalLink, CheckCircle2, Globe } from "lucide-react";

const INDUSTRY_ORDER = [
  "Automotive",
  "Aerospace & Aviation",
  "Energy & Oil & Gas",
  "Engineering & Manufacturing",
];

export default function CompanyDirectory({ companies, onSelectCompany }) {
  const grouped = INDUSTRY_ORDER.map((ind) => ({
    industry: ind,
    items: companies.filter((c) => c.industry === ind),
  }));

  return (
    <div className="space-y-6">
      {grouped.map(({ industry, items }) => (
        <div key={industry} className="space-y-2.5">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-[#0F2744]">{industry}</h3>
            <span className="text-xs text-slate-500 font-mono">
              {items.filter((c) => c.source_type !== "official_portal").length}/{items.length} automated APIs
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {items.map((c) => {
              const isAuto = c.source_type !== "official_portal";
              return (
                <div
                  key={c.slug}
                  className="bg-white border border-slate-200 rounded-xl px-4 py-3 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => onSelectCompany(c.slug)}
                        disabled={c.active_job_count === 0}
                        className={`text-sm font-semibold truncate text-left ${
                          c.active_job_count > 0
                            ? "text-[#0F172A] hover:text-[#2563EB] cursor-pointer"
                            : "text-slate-700 cursor-default"
                        }`}
                      >
                        {c.name}
                      </button>
                      {!c.is_target_list && (
                        <span className="text-[10px] font-medium px-1.5 py-0.2 rounded bg-sky-50 text-sky-700 border border-sky-200">
                          Bonus
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-2 mt-1 text-[11px] text-slate-500">
                      {isAuto ? (
                        <span className="inline-flex items-center gap-1 text-emerald-700 font-medium">
                          <CheckCircle2 className="w-3 h-3" />
                          API ({c.source_type})
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-slate-500">
                          <Globe className="w-3 h-3" />
                          Official portal
                        </span>
                      )}
                      {c.active_job_count > 0 && (
                        <span className="font-mono text-[#0F2744] font-semibold">
                          • {c.active_job_count} open
                        </span>
                      )}
                    </div>
                  </div>
                  <a
                    href={c.careers_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="p-2 rounded-lg border border-slate-200 text-slate-500 hover:text-[#0F2744] hover:bg-slate-50 shrink-0"
                    title={`Open ${c.name} official careers page`}
                    aria-label={`${c.name} careers`}
                  >
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                </div>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
