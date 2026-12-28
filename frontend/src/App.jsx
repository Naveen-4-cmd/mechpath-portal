import { useEffect, useMemo, useState } from "react";
import {
  Bookmark,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
  Database,
  Clock,
  AlertCircle,
  Loader2,
  CheckCircle2,
  ExternalLink,
} from "lucide-react";
import Navbar from "./components/Navbar";
import StatsStrip from "./components/StatsStrip";
import FilterBar from "./components/FilterBar";
import JobCard from "./components/JobCard";
import JobDetailModal from "./components/JobDetailModal";
import ReportModal from "./components/ReportModal";
import DigestModal from "./components/DigestModal";
import CompanyDirectory from "./components/CompanyDirectory";
import { fetchPortalData } from "./lib/api";
import { exportJobsToCSV, formatDateTime, isClosingSoon } from "./lib/format";

const PAGE_SIZE = 18;
const SAVED_KEY = "mechpath_saved_job_ids";

const EMPTY_FILTERS = {
  q: "",
  company: "",
  industry: "",
  role: "",
  jobType: "",
  location: "",
  region: "all",
  gradYear: "",
  experience: "",
  deadline: "",
  eligibility: "",
  includeExpired: false,
  sort: "relevance",
};

const TAB_TITLES = {
  home: {
    title: "Mechanical Engineering Jobs & Internships",
    subtitle:
      "Live verified opportunities discovered hourly from official company career APIs — curated for Final-Year B.Tech Mechanical Engineering students, 2027 graduates, and freshers.",
  },
  all: {
    title: "All Mechanical Engineering Openings",
    subtitle: "Search, filter, sort, and export every discovered opportunity across global employers.",
  },
  internships: {
    title: "Mechanical Engineering Internships & Co-ops",
    subtitle: "Verified internship, co-op, and student trainee programs across core engineering firms.",
  },
  get: {
    title: "Graduate Engineer Trainee (GET) & Apprenticeships",
    subtitle: "Structured graduate trainee, rotational, and apprenticeship pathways for fresh graduates.",
  },
  design: {
    title: "Design, CAD & CAE Engineering",
    subtitle: "SolidWorks, CATIA, Creo, NX, FEA, CFD, and mechanical product design roles.",
  },
  manufacturing: {
    title: "Manufacturing, Production & Quality",
    subtitle: "Assembly, tooling, welding, process, production, and quality engineering roles.",
  },
  "auto-aero": {
    title: "Automotive & Aerospace Engineering",
    subtitle: "Powertrain, chassis, propulsion, airframe, EV, and robotics engineering opportunities.",
  },
  saved: {
    title: "Saved Jobs & Bookmarks",
    subtitle: "Opportunities you bookmarked in this browser. Export them to CSV anytime.",
  },
  about: {
    title: "About MechPath & Monitored Companies",
    subtitle: "Full source transparency, accuracy policy, hourly sync log, and company directory.",
  },
};

export default function App() {
  const [activeTab, setActiveTab] = useState("home");
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [page, setPage] = useState(1);

  const [jobs, setJobs] = useState([]);
  const [companies, setCompanies] = useState([]);
  const [meta, setMeta] = useState(null);
  const [digest, setDigest] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  const [savedIds, setSavedIds] = useState(() => {
    try {
      return new Set(JSON.parse(localStorage.getItem(SAVED_KEY) || "[]"));
    } catch {
      return new Set();
    }
  });

  const [detailJob, setDetailJob] = useState(null);
  const [reportJob, setReportJob] = useState(null);
  const [digestOpen, setDigestOpen] = useState(false);
  const [toast, setToast] = useState("");

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setLoadError("");
      try {
        const data = await fetchPortalData();
        if (!cancelled) {
          setJobs(Array.isArray(data.jobs) ? data.jobs : []);
          setCompanies(Array.isArray(data.companies) ? data.companies : []);
          setMeta(data.meta || null);
          setDigest(data.digest || null);
        }
      } catch (err) {
        if (!cancelled) setLoadError(err.message || "Failed to load data.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? "" : cur)), 2800);
  };

  const toggleSave = (jobId) => {
    setSavedIds((prev) => {
      const next = new Set(prev);
      if (next.has(jobId)) {
        next.delete(jobId);
        showToast("Removed from saved jobs");
      } else {
        next.add(jobId);
        showToast("Saved to bookmarks");
      }
      localStorage.setItem(SAVED_KEY, JSON.stringify([...next]));
      return next;
    });
  };

  const handleShare = async (job) => {
    const shareText = `${job.company_name} — ${job.title} (${job.location})\nEligibility: ${job.eligibility_status}\nApply: ${job.apply_url}`;
    if (navigator.share) {
      try {
        await navigator.share({ title: job.title, text: shareText, url: job.apply_url });
        return;
      } catch {
        // fallback to clipboard
      }
    }
    try {
      await navigator.clipboard.writeText(shareText);
      showToast("Job link copied to clipboard");
    } catch {
      showToast("Copy failed — use the Apply button link");
    }
  };

  const handleTabChange = (tabId) => {
    setActiveTab(tabId);
    setPage(1);
    setFilters(EMPTY_FILTERS);
  };

  const handleQuickFilter = (kind) => {
    setPage(1);
    if (kind === "internships") {
      setActiveTab("internships");
      setFilters(EMPTY_FILTERS);
    } else if (kind === "get") {
      setActiveTab("get");
      setFilters(EMPTY_FILTERS);
    } else if (kind === "fulltime") {
      setActiveTab("all");
      setFilters({ ...EMPTY_FILTERS, jobType: "Full-Time" });
    } else if (kind === "closing") {
      setActiveTab("all");
      setFilters({ ...EMPTY_FILTERS, deadline: "closing_soon", sort: "closing_soon" });
    } else if (kind === "latest") {
      setActiveTab("all");
      setFilters({ ...EMPTY_FILTERS, sort: "latest" });
    } else {
      setActiveTab("all");
      setFilters(EMPTY_FILTERS);
    }
  };

  const handleSelectCompanyFromDir = (slug) => {
    setActiveTab("all");
    setFilters({ ...EMPTY_FILTERS, company: slug });
    setPage(1);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  // Dropdown facets from loaded jobs
  const facets = useMemo(() => {
    const compMap = new Map();
    const indSet = new Set();
    const locSet = new Set();
    for (const j of jobs) {
      if (j.status === "expired" && !filters.includeExpired) continue;
      const cur = compMap.get(j.company_slug) || { slug: j.company_slug, name: j.company_name, count: 0 };
      cur.count += 1;
      compMap.set(j.company_slug, cur);
      if (j.industry) indSet.add(j.industry);
      if (j.country) locSet.add(j.country);
    }
    return {
      companies: [...compMap.values()].sort((a, b) => a.name.localeCompare(b.name)),
      industries: [...indSet].sort(),
      locations: [...locSet].sort(),
    };
  }, [jobs, filters.includeExpired]);

  // Apply tab preset + user filters + sort
  const filteredJobs = useMemo(() => {
    const q = filters.q.trim().toLowerCase();
    const eligOrder = {
      Eligible: 1,
      "Potentially eligible": 2,
      "Eligibility not specified": 3,
      "Not eligible": 4,
    };

    const list = jobs.filter((j) => {
      // Tab-level slice
      if (activeTab === "saved" && !savedIds.has(j.id)) return false;
      if (activeTab === "internships" && j.job_type !== "Internship" && j.job_type !== "Co-op") return false;
      if (activeTab === "get" && j.job_type !== "Graduate Engineer Trainee" && j.job_type !== "Graduate Apprentice") {
        // Also match tags
        if (!(j.category_tags || []).includes("GET")) return false;
      }
      if (activeTab === "design" && j.normalized_role !== "Design & CAD" && !(j.category_tags || []).includes("Design & CAD")) {
        return false;
      }
      if (
        activeTab === "manufacturing" &&
        j.normalized_role !== "Manufacturing & Production" &&
        !(j.category_tags || []).includes("Manufacturing & Production")
      ) {
        return false;
      }
      if (
        activeTab === "auto-aero" &&
        j.industry !== "Automotive" &&
        j.industry !== "Aerospace & Aviation" &&
        !(j.category_tags || []).includes("Automotive & Aerospace")
      ) {
        return false;
      }

      if (!filters.includeExpired && j.status === "expired" && activeTab !== "saved") return false;

      if (q) {
        const hay = `${j.title} ${j.company_name} ${j.location} ${j.industry} ${j.summary || ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      if (filters.company && j.company_slug !== filters.company) return false;
      if (filters.industry && j.industry !== filters.industry) return false;
      if (filters.role && j.normalized_role !== filters.role && !(j.category_tags || []).includes(filters.role)) {
        return false;
      }
      if (filters.jobType) {
        if (filters.jobType === "Internship" && j.job_type !== "Internship" && j.job_type !== "Co-op") return false;
        else if (filters.jobType !== "Internship" && j.job_type !== filters.jobType) return false;
      }
      if (filters.location && j.country !== filters.location && !j.location.toLowerCase().includes(filters.location.toLowerCase())) {
        return false;
      }
      if (filters.region === "india" && !j.is_india) return false;
      if (filters.region === "international" && j.is_india) return false;
      if (filters.gradYear && !(j.graduation_years || []).includes(Number(filters.gradYear))) return false;
      if (filters.experience === "entry" && !(j.experience_years_min !== null && j.experience_years_min <= 1)) return false;
      if (filters.experience === "0-2" && !(j.experience_years_min !== null && j.experience_years_min <= 2)) return false;
      if (filters.experience === "senior" && !(j.experience_years_min !== null && j.experience_years_min >= 3)) return false;
      if (filters.experience === "unspecified" && j.experience_years_min !== null) return false;
      if (filters.deadline === "has_deadline" && !j.application_deadline) return false;
      if (filters.deadline === "closing_soon" && !isClosingSoon(j.application_deadline)) return false;
      if (filters.eligibility && j.eligibility_status !== filters.eligibility) return false;
      return true;
    });

    list.sort((a, b) => {
      if (filters.sort === "latest") {
        return (b.discovered_at || "").localeCompare(a.discovered_at || "");
      }
      if (filters.sort === "verified") {
        if (a.is_verified !== b.is_verified) return a.is_verified ? -1 : 1;
        return (b.last_verified_at || "").localeCompare(a.last_verified_at || "");
      }
      if (filters.sort === "closing_soon") {
        if (!a.application_deadline && !b.application_deadline) return (b.relevance_score || 0) - (a.relevance_score || 0);
        if (!a.application_deadline) return 1;
        if (!b.application_deadline) return -1;
        return a.application_deadline.localeCompare(b.application_deadline);
      }
      if (filters.sort === "company") {
        const c = a.company_name.localeCompare(b.company_name);
        return c !== 0 ? c : a.title.localeCompare(b.title);
      }
      // Best match (relevance): Eligible first -> active/verified -> score
      const ea = eligOrder[a.eligibility_status] ?? 5;
      const eb = eligOrder[b.eligibility_status] ?? 5;
      if (ea !== eb) return ea - eb;
      if (a.is_india !== b.is_india && activeTab === "home") return a.is_india ? -1 : 1;
      if (a.is_verified !== b.is_verified) return a.is_verified ? -1 : 1;
      return (b.relevance_score || 0) - (a.relevance_score || 0);
    });

    return list;
  }, [jobs, activeTab, filters, savedIds]);

  const totalPages = Math.max(1, Math.ceil(filteredJobs.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pageJobs = filteredJobs.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  const headerInfo = TAB_TITLES[activeTab] || TAB_TITLES.home;

  const handleFiltersChange = (next) => {
    setFilters(next);
    setPage(1);
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F6F8FB]">
      <Navbar
        activeTab={activeTab}
        onTabChange={handleTabChange}
        savedCount={savedIds.size}
        onOpenDigest={() => setDigestOpen(true)}
      />

      <main className="flex-1 max-w-[1400px] w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8 space-y-6">
        {/* Page Heading */}
        <section className="flex flex-col md:flex-row md:items-end justify-between gap-4">
          <div className="max-w-3xl">
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#0F2744]">
              {headerInfo.title}
            </h1>
            <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">{headerInfo.subtitle}</p>
          </div>
          {meta && activeTab !== "about" && (
            <div className="flex items-center gap-2 text-xs text-slate-600 shrink-0 bg-white border border-slate-200 rounded-lg px-3 py-2">
              <ShieldCheck className="w-4 h-4 text-emerald-600 shrink-0" />
              <span>
                <strong className="font-mono text-[#0F2744]">{meta.verified_count ?? 0}</strong> verified live links •{" "}
                <strong className="font-mono text-[#0F2744]">{meta.companies_monitored ?? 0}</strong> companies tracked
              </span>
            </div>
          )}
        </section>

        {/* Loading / Error */}
        {loading ? (
          <div className="bg-white border border-slate-200 rounded-2xl p-12 flex flex-col items-center justify-center gap-3 text-slate-500">
            <Loader2 className="w-6 h-6 animate-spin text-[#2563EB]" />
            <p className="text-sm">Loading verified Mechanical Engineering listings...</p>
          </div>
        ) : loadError ? (
          <div className="bg-rose-50 border border-rose-200 rounded-2xl p-8 text-center space-y-2">
            <AlertCircle className="w-7 h-7 text-rose-600 mx-auto" />
            <h2 className="text-sm font-semibold text-rose-900">Unable to load job data</h2>
            <p className="text-xs text-rose-800">{loadError}</p>
          </div>
        ) : activeTab === "about" ? (
          <div className="space-y-8">
            {/* Reliability Principles */}
            <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {[
                {
                  icon: ShieldCheck,
                  title: "Accuracy Over Volume",
                  body: "Every listing originates from an official public ATS API (SmartRecruiters, Workday CXS, Oracle HCM, Greenhouse, Lever, Arbeitnow). We never invent deadlines, CGPA cutoffs, or fake openings.",
                },
                {
                  icon: Clock,
                  title: "Automated Hourly Updates",
                  body: "GitHub Actions executes the discovery pipeline every hour on UTC schedule, deduplicates postings, checks HTTP link liveness, marks 404/410 jobs expired, and updates the database only after a successful run.",
                },
                {
                  icon: Database,
                  title: "Evidence-Based Eligibility",
                  body: "Roles are classified strictly as Eligible, Potentially eligible, Not eligible, or Eligibility not specified using extracted experience requirements, graduation batch, and degree wording.",
                },
              ].map((card) => {
                const Icon = card.icon;
                return (
                  <div key={card.title} className="bg-white border border-slate-200 rounded-xl p-5 space-y-2">
                    <div className="w-9 h-9 rounded-lg bg-[#EFF6FF] flex items-center justify-center">
                      <Icon className="w-5 h-5 text-[#1D4372]" />
                    </div>
                    <h2 className="text-sm font-semibold text-[#0F2744]">{card.title}</h2>
                    <p className="text-xs text-slate-600 leading-relaxed">{card.body}</p>
                  </div>
                );
              })}
            </section>

            {/* Recent Discovery Runs Audit Table */}
            {meta?.recent_runs?.length > 0 && (
              <section className="bg-white border border-slate-200 rounded-xl overflow-hidden">
                <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-[#0F2744]">Recent Automated Discovery Runs</h2>
                  <span className="text-[11px] font-mono text-slate-500">Hourly UTC scheduler log</span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 text-slate-500 uppercase text-[11px]">
                      <tr>
                        <th className="px-4 py-2.5 font-medium">Completed</th>
                        <th className="px-4 py-2.5 font-medium">Status</th>
                        <th className="px-4 py-2.5 font-medium">Sources OK</th>
                        <th className="px-4 py-2.5 font-medium">Fetched</th>
                        <th className="px-4 py-2.5 font-medium">Mechanical</th>
                        <th className="px-4 py-2.5 font-medium">New Added</th>
                        <th className="px-4 py-2.5 font-medium">Duplicates</th>
                        <th className="px-4 py-2.5 font-medium">Links Verified</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 font-mono">
                      {meta.recent_runs.map((r) => (
                        <tr key={r.id} className="hover:bg-slate-50">
                          <td className="px-4 py-2.5 text-slate-700 whitespace-nowrap">
                            {formatDateTime(r.finished_at || r.started_at)}
                          </td>
                          <td className="px-4 py-2.5">
                            <span
                              className={`px-2 py-0.5 rounded text-[10px] font-semibold font-sans ${
                                r.status === "success"
                                  ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                                  : r.status === "partial_success"
                                  ? "bg-amber-50 text-amber-800 border border-amber-200"
                                  : "bg-rose-50 text-rose-700 border border-rose-200"
                              }`}
                            >
                              {r.status}
                            </span>
                          </td>
                          <td className="px-4 py-2.5">{r.sources_succeeded}/{r.sources_attempted}</td>
                          <td className="px-4 py-2.5">{r.raw_jobs_fetched}</td>
                          <td className="px-4 py-2.5">{r.relevant_jobs_found}</td>
                          <td className="px-4 py-2.5 text-emerald-700 font-semibold">{r.new_jobs_added}</td>
                          <td className="px-4 py-2.5 text-slate-500">{r.duplicates_skipped}</td>
                          <td className="px-4 py-2.5">{r.links_verified}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {/* Full Company Directory */}
            <section className="space-y-4">
              <div>
                <h2 className="text-lg font-bold text-[#0F2744]">
                  Monitored Company Database ({companies.length} Companies)
                </h2>
                <p className="text-xs text-slate-600 mt-1">
                  All requested target companies across Automotive, Aerospace &amp; Aviation, Energy
                  &amp; Oil &amp; Gas, and Engineering &amp; Manufacturing, plus verified bonus
                  global employers. Companies without a public ATS JSON API link directly to their
                  official career portals — we never bypass CAPTCHAs, authentication, or robots.txt.
                </p>
              </div>
              <CompanyDirectory companies={companies} onSelectCompany={handleSelectCompanyFromDir} />
            </section>
          </div>
        ) : (
          <>
            {activeTab === "home" && <StatsStrip meta={meta} onQuickFilter={handleQuickFilter} />}

            <FilterBar
              filters={filters}
              onChange={handleFiltersChange}
              onReset={() => {
                setFilters(EMPTY_FILTERS);
                setPage(1);
              }}
              onExportCSV={() => {
                exportJobsToCSV(filteredJobs, `mechpath-${activeTab}.csv`);
                showToast(`Exported ${filteredJobs.length} listings to CSV`);
              }}
              companies={facets.companies}
              industries={facets.industries}
              locations={facets.locations}
              resultCount={filteredJobs.length}
            />

            {pageJobs.length === 0 ? (
              <div className="bg-white border border-slate-200 rounded-2xl p-12 text-center space-y-3">
                {activeTab === "saved" ? (
                  <>
                    <Bookmark className="w-8 h-8 text-slate-300 mx-auto" />
                    <h2 className="text-base font-semibold text-slate-800">No saved jobs yet</h2>
                    <p className="text-xs text-slate-500 max-w-sm mx-auto">
                      Click the bookmark icon on any opportunity to save it here for quick review and CSV export.
                    </p>
                    <button
                      onClick={() => handleTabChange("all")}
                      className="px-4 py-2 rounded-lg text-xs font-semibold bg-[#0F2744] text-white cursor-pointer"
                    >
                      Browse All Opportunities
                    </button>
                  </>
                ) : (
                  <>
                    <AlertCircle className="w-8 h-8 text-slate-300 mx-auto" />
                    <h2 className="text-base font-semibold text-slate-800">No matching listings found</h2>
                    <p className="text-xs text-slate-500">
                      Try clearing a filter or broadening your search query.
                    </p>
                    <button
                      onClick={() => setFilters(EMPTY_FILTERS)}
                      className="px-4 py-2 rounded-lg text-xs font-semibold bg-[#0F2744] text-white cursor-pointer"
                    >
                      Clear Filters
                    </button>
                  </>
                )}
              </div>
            ) : (
              <>
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                  {pageJobs.map((job) => (
                    <JobCard
                      key={job.id}
                      job={job}
                      isSaved={savedIds.has(job.id)}
                      onToggleSave={toggleSave}
                      onOpenDetails={setDetailJob}
                      onReport={setReportJob}
                      onShare={handleShare}
                    />
                  ))}
                </div>

                {/* Pagination */}
                {totalPages > 1 && (
                  <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-2">
                    <span className="text-xs text-slate-500 font-mono">
                      Showing {(safePage - 1) * PAGE_SIZE + 1}–
                      {Math.min(safePage * PAGE_SIZE, filteredJobs.length)} of{" "}
                      {filteredJobs.length.toLocaleString()}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => {
                          setPage((p) => Math.max(1, p - 1));
                          window.scrollTo({ top: 220, behavior: "smooth" });
                        }}
                        disabled={safePage <= 1}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 disabled:opacity-40 cursor-pointer"
                      >
                        <ChevronLeft className="w-4 h-4" /> Prev
                      </button>
                      <span className="px-3 py-1.5 text-xs font-mono text-slate-700">
                        Page {safePage} / {totalPages}
                      </span>
                      <button
                        onClick={() => {
                          setPage((p) => Math.min(totalPages, p + 1));
                          window.scrollTo({ top: 220, behavior: "smooth" });
                        }}
                        disabled={safePage >= totalPages}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 disabled:opacity-40 cursor-pointer"
                      >
                        Next <ChevronRight className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                )}
              </>
            )}
          </>
        )}
      </main>

      {/* Footer */}
      <footer className="bg-[#0F2744] text-blue-100/80 border-t border-[#1D4372] mt-12">
        <div className="max-w-[1400px] mx-auto px-4 sm:px-6 lg:px-8 py-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 text-xs">
          <div className="space-y-1">
            <div className="font-semibold text-white text-sm">
              MechPath — Automated Mechanical Engineering Opportunity Portal
            </div>
            <p className="text-blue-200/75 max-w-xl">
              Built for Final-Year B.Tech Mechanical Engineering students (2027 batch &amp; freshers).
              All Apply buttons redirect directly to official company application portals. Verify final
              eligibility on the employer site before applying.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-4 shrink-0">
            <button
              onClick={() => handleTabChange("about")}
              className="hover:text-white underline underline-offset-4 cursor-pointer"
            >
              Companies &amp; Sources
            </button>
            <button
              onClick={() => setDigestOpen(true)}
              className="hover:text-white underline underline-offset-4 cursor-pointer"
            >
              Daily / Weekly Digest
            </button>
            <span className="inline-flex items-center gap-1 text-blue-200/70">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
              Zero fake listings
            </span>
          </div>
        </div>
      </footer>

      {/* Modals */}
      <JobDetailModal
        job={detailJob}
        isSaved={detailJob ? savedIds.has(detailJob.id) : false}
        onToggleSave={toggleSave}
        onClose={() => setDetailJob(null)}
        onReport={setReportJob}
        onShare={handleShare}
      />
      <ReportModal job={reportJob} onClose={() => setReportJob(null)} />
      {digestOpen && <DigestModal digest={digest} onClose={() => setDigestOpen(false)} />}

      {/* Toast notification */}
      {toast && (
        <div
          className="fixed bottom-5 right-5 z-50 bg-[#0F2744] text-white text-xs font-medium px-4 py-2.5 rounded-lg shadow-lg border border-blue-400/30 flex items-center gap-2"
          role="status"
        >
          <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          {toast}
        </div>
      )}
    </div>
  );
}
