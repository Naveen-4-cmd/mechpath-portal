import { useState } from "react";
import { Search, SlidersHorizontal, Download, RotateCcw, ChevronDown, ChevronUp } from "lucide-react";

const ROLE_OPTIONS = [
  "Internship",
  "GET",
  "Design & CAD",
  "Manufacturing & Production",
  "Quality & Testing",
  "Thermal & HVAC",
  "R&D",
  "Automotive & Aerospace",
  "Maintenance & Project",
  "General Mechanical",
];

const ELIGIBILITY_OPTIONS = [
  "Eligible",
  "Potentially eligible",
  "Eligibility not specified",
  "Not eligible",
];

export default function FilterBar({
  filters,
  onChange,
  onReset,
  onExportCSV,
  companies,
  industries,
  locations,
  resultCount,
}) {
  const [showAdvanced, setShowAdvanced] = useState(false);

  const set = (key, value) => onChange({ ...filters, [key]: value });

  const activeFilterCount = Object.entries(filters).filter(([k, v]) => {
    if (k === "q" || k === "sort" || k === "includeExpired") return false;
    return v !== "" && v !== "all";
  }).length;

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-[0_1px_2px_rgba(15,23,42,0.03)] space-y-3">
      {/* Top Row: Search + Sort + Filter Toggle + CSV */}
      <div className="flex flex-col lg:flex-row gap-2.5">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            id="job-search-input"
            type="text"
            value={filters.q}
            onChange={(e) => set("q", e.target.value)}
            placeholder="Search by job title, company (e.g., Bosch, Boeing, SpaceX), skill, or city..."
            className="w-full pl-10 pr-4 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-lg text-slate-900 placeholder:text-slate-400 focus:bg-white focus:border-[#2563EB] transition-colors"
          />
        </div>

        <div className="flex flex-wrap sm:flex-nowrap items-center gap-2">
          <select
            aria-label="Sort opportunities"
            value={filters.sort}
            onChange={(e) => set("sort", e.target.value)}
            className="flex-1 sm:flex-none px-3 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-lg text-slate-800 font-medium cursor-pointer"
          >
            <option value="relevance">Sort: Best Match</option>
            <option value="latest">Sort: Latest Opportunities</option>
            <option value="verified">Sort: Recently Verified</option>
            <option value="closing_soon">Sort: Closing Soon</option>
            <option value="company">Sort: Company Name</option>
          </select>

          <button
            onClick={() => setShowAdvanced((v) => !v)}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2.5 text-sm font-medium rounded-lg border transition-colors cursor-pointer whitespace-nowrap ${
              showAdvanced || activeFilterCount > 0
                ? "bg-[#0F2744] text-white border-[#0F2744]"
                : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
            }`}
          >
            <SlidersHorizontal className="w-4 h-4" />
            <span>Filters</span>
            {activeFilterCount > 0 && (
              <span className="font-mono text-xs bg-blue-500 text-white px-1.5 rounded-full tabular-nums">
                {activeFilterCount}
              </span>
            )}
            {showAdvanced ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>

          <button
            onClick={onExportCSV}
            className="inline-flex items-center gap-1.5 px-3.5 py-2.5 text-sm font-medium rounded-lg border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 hover:text-[#0F2744] transition-colors cursor-pointer whitespace-nowrap"
            title="Export filtered results to CSV"
          >
            <Download className="w-4 h-4" />
            <span className="hidden sm:inline">CSV</span>
          </button>
        </div>
      </div>

      {/* Quick Toggle Pills */}
      <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
        <div className="flex flex-wrap items-center gap-1.5">
          {[
            { label: "All Regions", key: "region", val: "all" },
            { label: "India", key: "region", val: "india" },
            { label: "International", key: "region", val: "international" },
          ].map((p) => {
            const active = filters[p.key] === p.val;
            return (
              <button
                key={p.val}
                onClick={() => set(p.key, p.val)}
                className={`px-2.5 py-1 rounded-md text-xs font-medium border transition-colors cursor-pointer ${
                  active
                    ? "bg-[#EFF6FF] text-[#1D4ED8] border-[#BFDBFE]"
                    : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                }`}
              >
                {p.label}
              </button>
            );
          })}
          <span className="h-4 w-px bg-slate-200 mx-1 hidden sm:inline-block" />
          <button
            onClick={() => set("eligibility", filters.eligibility === "Eligible" ? "" : "Eligible")}
            className={`px-2.5 py-1 rounded-md text-xs font-medium border transition-colors cursor-pointer ${
              filters.eligibility === "Eligible"
                ? "bg-emerald-50 text-emerald-800 border-emerald-300"
                : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
            }`}
          >
            Eligible Only
          </button>
          <button
            onClick={() => set("includeExpired", !filters.includeExpired)}
            className={`px-2.5 py-1 rounded-md text-xs font-medium border transition-colors cursor-pointer ${
              filters.includeExpired
                ? "bg-slate-800 text-white border-slate-800"
                : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
            }`}
          >
            Show Expired
          </button>
        </div>

        <div className="flex items-center gap-3 text-xs text-slate-500">
          <span className="font-mono tabular-nums">
            <strong className="text-slate-800">{resultCount.toLocaleString()}</strong> matches
          </span>
          {(activeFilterCount > 0 || filters.q) && (
            <button
              onClick={onReset}
              className="inline-flex items-center gap-1 text-[#2563EB] hover:underline font-medium cursor-pointer"
            >
              <RotateCcw className="w-3 h-3" />
              Reset
            </button>
          )}
        </div>
      </div>

      {/* Expandable 10-Filter Grid */}
      {showAdvanced && (
        <div className="pt-3 border-t border-slate-100 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <FilterSelect label="Company" value={filters.company} onChange={(v) => set("company", v)}>
            <option value="">All Companies</option>
            {companies.map((c) => (
              <option key={c.slug} value={c.slug}>
                {c.name} ({c.count})
              </option>
            ))}
          </FilterSelect>

          <FilterSelect label="Industry" value={filters.industry} onChange={(v) => set("industry", v)}>
            <option value="">All Industries</option>
            {industries.map((ind) => (
              <option key={ind} value={ind}>
                {ind}
              </option>
            ))}
          </FilterSelect>

          <FilterSelect label="Job Role" value={filters.role} onChange={(v) => set("role", v)}>
            <option value="">All Roles</option>
            {ROLE_OPTIONS.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </FilterSelect>

          <FilterSelect label="Job Type" value={filters.jobType} onChange={(v) => set("jobType", v)}>
            <option value="">All Types</option>
            <option value="Internship">Internship / Co-op</option>
            <option value="Graduate Engineer Trainee">Graduate Engineer Trainee</option>
            <option value="Graduate Apprentice">Graduate Apprentice</option>
            <option value="Full-Time">Full-Time</option>
          </FilterSelect>

          <FilterSelect label="Location / Country" value={filters.location} onChange={(v) => set("location", v)}>
            <option value="">All Locations</option>
            {locations.map((loc) => (
              <option key={loc} value={loc}>
                {loc}
              </option>
            ))}
          </FilterSelect>

          <FilterSelect label="Region" value={filters.region} onChange={(v) => set("region", v)}>
            <option value="all">India &amp; International</option>
            <option value="india">India Only</option>
            <option value="international">International Only</option>
          </FilterSelect>

          <FilterSelect label="Graduation Year" value={filters.gradYear} onChange={(v) => set("gradYear", v)}>
            <option value="">Any Year</option>
            <option value="2027">2027 Graduates</option>
            <option value="2026">2026 Graduates</option>
            <option value="2028">2028 Graduates</option>
          </FilterSelect>

          <FilterSelect label="Experience" value={filters.experience} onChange={(v) => set("experience", v)}>
            <option value="">Any Experience</option>
            <option value="entry">0–1 Years / Fresher</option>
            <option value="0-2">Up to 2 Years</option>
            <option value="unspecified">Not Specified</option>
            <option value="senior">3+ Years</option>
          </FilterSelect>

          <FilterSelect label="Application Deadline" value={filters.deadline} onChange={(v) => set("deadline", v)}>
            <option value="">Any Deadline</option>
            <option value="closing_soon">Closing Soon (14 days)</option>
            <option value="has_deadline">Has Explicit Deadline</option>
          </FilterSelect>

          <FilterSelect label="Eligibility Status" value={filters.eligibility} onChange={(v) => set("eligibility", v)}>
            <option value="">All Statuses</option>
            {ELIGIBILITY_OPTIONS.map((el) => (
              <option key={el} value={el}>
                {el}
              </option>
            ))}
          </FilterSelect>
        </div>
      )}
    </div>
  );
}

function FilterSelect({ label, value, onChange, children }) {
  return (
    <label className="block space-y-1">
      <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wide">{label}</span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full px-2.5 py-2 text-xs bg-slate-50 border border-slate-200 rounded-lg text-slate-800 focus:bg-white focus:border-[#2563EB] cursor-pointer"
      >
        {children}
      </select>
    </label>
  );
}
