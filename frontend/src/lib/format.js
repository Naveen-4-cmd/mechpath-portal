export function formatDate(iso) {
  if (!iso) return "Not specified";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function formatDateTime(iso) {
  if (!iso) return "Never";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
    timeZoneName: "short",
  });
}

export function timeAgo(iso) {
  if (!iso) return "Not yet";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const diffSec = Math.max(0, Math.floor((Date.now() - d.getTime()) / 1000));
  if (diffSec < 60) return "just now";
  const m = Math.floor(diffSec / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 48) return `${h}h ago`;
  const days = Math.floor(h / 24);
  return `${days}d ago`;
}

export function timeUntil(iso) {
  if (!iso) return "Scheduled hourly";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "Scheduled hourly";
  const diffSec = Math.floor((d.getTime() - Date.now()) / 1000);
  if (diffSec <= 0) return "Due now";
  const m = Math.ceil(diffSec / 60);
  if (m < 60) return `in ${m} min`;
  const h = Math.floor(m / 60);
  return `in ${h}h ${m % 60}m`;
}

export function isClosingSoon(deadlineIso) {
  if (!deadlineIso) return false;
  const now = new Date();
  now.setHours(0, 0, 0, 0);
  const target = new Date(deadlineIso);
  if (Number.isNaN(target.getTime())) return false;
  const days = (target.getTime() - now.getTime()) / (1000 * 60 * 60 * 24);
  return days >= 0 && days <= 14;
}

export function exportJobsToCSV(jobs, filename = "mechpath-opportunities.csv") {
  const headers = [
    "Company",
    "Industry",
    "Job Title",
    "Role Category",
    "Job Type",
    "Location",
    "Country",
    "Work Mode",
    "Experience Requirement",
    "Eligible Graduation Years",
    "Degree Requirement",
    "Branch Requirement",
    "Application Deadline",
    "Date Discovered",
    "Last Verified",
    "Eligibility Status",
    "Link Status",
    "Official Apply URL",
    "Source URL",
  ];
  const esc = (v) => {
    const s = Array.isArray(v) ? v.join(" / ") : v == null ? "" : String(v);
    return `"${s.replace(/"/g, '""')}"`;
  };
  const rows = jobs.map((j) => [
    j.company_name,
    j.industry,
    j.title,
    j.normalized_role,
    j.job_type,
    j.location,
    j.country,
    j.work_mode,
    j.experience_level,
    j.graduation_years,
    j.degree_requirement,
    j.branch_requirement,
    j.application_deadline,
    j.discovered_at,
    j.last_verified_at,
    j.eligibility_status,
    j.status,
    j.apply_url,
    j.source_url,
  ]);
  const csv = [headers.map(esc).join(","), ...rows.map((r) => r.map(esc).join(","))].join("\r\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export function getInitials(name) {
  if (!name) return "M";
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[1][0]).toUpperCase();
}

export function eligibilityStyles(status) {
  switch (status) {
    case "Eligible":
      return "bg-emerald-50 text-emerald-800 border-emerald-200";
    case "Potentially eligible":
      return "bg-amber-50 text-amber-800 border-amber-200";
    case "Not eligible":
      return "bg-rose-50 text-rose-800 border-rose-200";
    default:
      return "bg-slate-100 text-slate-700 border-slate-200";
  }
}
