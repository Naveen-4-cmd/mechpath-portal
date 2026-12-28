import { useState } from "react";
import { Menu, X, Bell, Bookmark, Cog } from "lucide-react";

export const NAV_ITEMS = [
  { id: "home", label: "Home" },
  { id: "all", label: "All Jobs" },
  { id: "internships", label: "Internships" },
  { id: "get", label: "Graduate Engineer Trainee", shortLabel: "GET" },
  { id: "design", label: "Design & CAD" },
  { id: "manufacturing", label: "Manufacturing & Production", shortLabel: "Manufacturing" },
  { id: "auto-aero", label: "Automotive & Aerospace", shortLabel: "Auto & Aero" },
  { id: "saved", label: "Saved Jobs" },
  { id: "about", label: "About" },
];

export default function Navbar({ activeTab, onTabChange, savedCount, onOpenDigest }) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleSelect = (id) => {
    onTabChange(id);
    setMobileOpen(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <header className="sticky top-0 z-40 bg-[#0F2744] text-white border-b border-[#1D4372] shadow-sm">
      <div className="max-w-[1400px] mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16 gap-3">
          {/* Brand */}
          <button
            onClick={() => handleSelect("home")}
            className="flex items-center gap-2.5 text-left shrink-0 cursor-pointer group"
            aria-label="MechPath Home"
          >
            <div className="w-9 h-9 rounded-lg bg-[#1B3B64] border border-blue-400/30 flex items-center justify-center group-hover:bg-[#234A7C] transition-colors">
              <Cog className="w-5 h-5 text-blue-300" />
            </div>
            <div className="leading-tight">
              <div className="font-semibold tracking-tight text-base text-white">MechPath</div>
              <div className="text-[11px] text-blue-200/80 font-medium hidden sm:block">
                B.Tech Mechanical Portal
              </div>
            </div>
          </button>

          {/* Desktop Navigation — all 9 items */}
          <nav className="hidden xl:flex items-center gap-0.5 overflow-x-auto" aria-label="Main navigation">
            {NAV_ITEMS.map((item) => {
              const active = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => handleSelect(item.id)}
                  className={`px-3 py-2 rounded-md text-[13px] font-medium whitespace-nowrap transition-colors cursor-pointer flex items-center gap-1.5 ${
                    active
                      ? "bg-white text-[#0F2744] shadow-xs"
                      : "text-blue-100 hover:text-white hover:bg-white/10"
                  }`}
                >
                  {item.id === "saved" && <Bookmark className="w-3.5 h-3.5" />}
                  <span>{item.shortLabel || item.label}</span>
                  {item.id === "saved" && savedCount > 0 && (
                    <span
                      className={`text-[11px] font-mono px-1.5 py-0.2 rounded-full tabular-nums ${
                        active ? "bg-[#0F2744] text-white" : "bg-blue-500/30 text-blue-100"
                      }`}
                    >
                      {savedCount}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* Right actions */}
          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={onOpenDigest}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-md text-xs font-medium bg-[#2563EB] hover:bg-[#1D4ED8] text-white transition-colors cursor-pointer"
              title="Daily & Weekly Digest and Email Alerts"
            >
              <Bell className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Alerts &amp; Digest</span>
            </button>

            <button
              onClick={() => setMobileOpen((v) => !v)}
              className="xl:hidden p-2 rounded-md text-blue-100 hover:text-white hover:bg-white/10 cursor-pointer"
              aria-label="Toggle navigation menu"
            >
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>
      </div>

      {/* Tablet / Mobile dropdown navigation */}
      {mobileOpen && (
        <nav
          className="xl:hidden bg-[#0A1B30] border-t border-[#1D4372] px-4 py-3 grid grid-cols-1 sm:grid-cols-2 gap-1"
          aria-label="Mobile navigation"
        >
          {NAV_ITEMS.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => handleSelect(item.id)}
                className={`px-3 py-2.5 rounded-md text-sm font-medium text-left flex items-center justify-between cursor-pointer ${
                  active
                    ? "bg-white text-[#0F2744]"
                    : "text-blue-100 hover:bg-white/10 hover:text-white"
                }`}
              >
                <span>{item.label}</span>
                {item.id === "saved" && savedCount > 0 && (
                  <span className="text-xs font-mono px-2 py-0.5 rounded-full bg-blue-600 text-white tabular-nums">
                    {savedCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      )}
    </header>
  );
}
