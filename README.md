# MechPath — Automated Mechanical Engineering Jobs & Internships Portal

An automated, zero-cost-friendly job and internship discovery portal built specifically for **Final-Year B.Tech Mechanical Engineering students (2027 graduates, freshers, interns, and Graduate Engineer Trainees)**.

## Architecture Overview

```
GitHub Actions (hourly cron: 0 * * * *)
        │
        ▼
Python Discovery Engine (scraper/)
  ├── SmartRecruiters Public API   (Bosch, Continental, Thales)
  ├── Workday CXS Public API       (Boeing, Rolls-Royce, GE Aerospace, GE Vernova,
  │                                 Collins Aerospace, GM, ABB, Hitachi, Shell, BP, Northrop Grumman)
  ├── Oracle Cloud HCM Public API  (Honeywell, Emerson, Ford)
  ├── Greenhouse Boards API        (SpaceX, Rocket Lab, Relativity Space, Anduril,
  │                                 Vast, Astranis, Lucid Motors, Waymo, Nuro,
  │                                 Motional, Figure AI, Redwood Materials, Oklo)
  ├── Lever Postings API           (Zoox, Sila)
  └── Arbeitnow Public Feed        (Global multi-company feed)
        │
        ▼
Strict Mechanical Classifier + Evidence-Based Eligibility Parser
  ├── Excludes software, IT, finance, HR, civil, VLSI/ASIC, SCADA/PLC
  ├── Classifies: Eligible | Potentially eligible | Not eligible | Eligibility not specified
  ├── Deduplicates via SHA-256 canonical key (company + normalized title + location)
  └── Concurrent HTTP link liveness verifier (marks 404/410 expired, logs 403/timeout as unverified)
        │
        ├── SQLite DB (data/mechjobs.db)
        ├── Optional Supabase PostgreSQL sync (db/schema.sql)
        ├── Atomic static JSON snapshots (frontend/public/data/*.json)
        └── Daily & weekly opportunity digests (digest.json + optional Resend email)
        │
        ▼
React 19 + Vite + Tailwind CSS v4 Frontend (hosted free on Vercel / Netlify / GitHub Pages)
  + Optional FastAPI REST API (backend/main.py)
```

## Features Included

- **9 Dedicated Views:** Home, All Jobs, Internships, Graduate Engineer Trainee, Design & CAD, Manufacturing & Production, Automotive & Aerospace, Saved Jobs, About (with monitored companies + hourly audit log).
- **8 Homepage Dashboard Metrics:** Total opportunities, Newly added (48h), Internships & Co-op, Full-time openings, GET & Apprentice openings, Closing soon (14d), Last successful DB update, Next scheduled search.
- **10 Filters + Search + 4 Sort Options:** Company, Industry, Job Role, Job Type, Location, India vs. International, Graduation Year, Experience Requirement, Application Deadline, Eligibility Status. Sort by Best Match, Latest, Recently Verified, Closing Soon, Company Name.
- **Student Utilities:** Bookmarking (`localStorage`), New / Expired / Verified / Unverified badges, Report Incorrect Listing modal, Share link, Export filtered listings to CSV, Daily & Weekly Digest summaries, Email alerts signup.
- **Honest Accuracy Guarantees:** Never invents deadlines, CGPA cutoffs, backlog rules, graduation years, or fake job postings. Never claims the database updated if a scheduled run failed. Never bypasses CAPTCHAs, authentication, or `robots.txt`.

## Free-Tier Service Verification

| Layer | Service | Free-Tier Limits (verify current terms before scaling) |
| --- | --- | --- |
| Source Code & Scheduler | **GitHub + GitHub Actions** | Public repos get unlimited Actions minutes for scheduled hourly discovery (`0 * * * *`). |
| Frontend Hosting & Subdomain | **Vercel Hobby** / **Netlify Free** / **GitHub Pages** | Free SSL + free `*.vercel.app` / `*.netlify.app` / `*.github.io` subdomain. Zero cold starts via static JSON snapshots. |
| Cloud Database (optional) | **Supabase Free Tier** | 500 MB PostgreSQL database (auto-pauses after 7 days of inactivity — mitigated by static JSON snapshots). |
| Email Alerts (optional) | **Resend Free Tier** | 100 emails/day free via `RESEND_API_KEY`. |
| Backend API (optional) | **Render / Railway / Fly.io** | Deploy `backend/main.py` if you want centralized DB persistence for reports & email subscriptions. |

## Local Development & Verification

### 1. Python discovery engine & tests
```bash
pip install -r requirements.txt
pytest -v
python -m scraper.run_discovery --verify-limit 200
```

### 2. Optional FastAPI backend
```bash
uvicorn backend.main:app --reload --port 8000
# API docs: http://localhost:8000/docs
```

### 3. React frontend
```bash
cd frontend
npm install
npm run dev      # http://localhost:5173
npm run build    # production bundle -> frontend/dist
```

## Public Deployment Instructions

### Option A: Vercel (Free `*.vercel.app` subdomain)
1. Push this repository to GitHub.
2. Import the repository at https://vercel.com/new (Vercel automatically reads `vercel.json`).
3. Click **Deploy** — you immediately receive `https://<project-name>.vercel.app`.
4. Hourly GitHub Actions commits updated `frontend/public/data/*.json`, which automatically triggers a fresh Vercel deployment.

### Option B: Netlify (Free `*.netlify.app` subdomain)
1. Connect the GitHub repo in Netlify (reads `netlify.toml` automatically).
2. Receive `https://<project-name>.netlify.app`.

### Option C: GitHub Pages (Free `*.github.io` subdomain, zero extra accounts!)
1. Push to GitHub.
2. Go to **Settings → Pages → Source: GitHub Actions**.
3. The included `.github/workflows/deploy_pages.yml` builds and publishes automatically.

### Optional Secrets (GitHub Repo → Settings → Secrets and variables → Actions)
- `SUPABASE_URL` — Your Supabase project URL (run `db/schema.sql` once in Supabase SQL Editor).
- `SUPABASE_SERVICE_ROLE_KEY` — Service role key to mirror jobs hourly into PostgreSQL.
- `RESEND_API_KEY` — Free Resend key to send daily/weekly email digests.
- `ALERT_FROM_EMAIL` — Verified sender address (e.g., `MechPath <alerts@yourdomain.com>`).

### Optional Frontend Env Var (Vercel / Netlify)
- `VITE_API_BASE_URL` — URL of your deployed FastAPI backend (enables centralized Report & Email Subscription storage). When unset, the site works seamlessly in zero-cost static mode.

## Maintenance & Adding New Companies

1. Edit `scraper/companies.py` to add a new company entry with `source_type` set to `greenhouse`, `lever`, `smartrecruiters`, `workday`, `oracle_hcm`, `arbeitnow`, or `official_portal`.
2. Run `pytest -v` to verify target list integrity and classifier accuracy.
3. Run `python -m scraper.run_discovery --verify-limit 200` to test locally before pushing.
4. Check `data/discovery_log.json` or the **About → Recent Automated Discovery Runs** table on the website for per-source errors or rate limits.

## Monitored Companies

Covers all **48 requested target companies** across:
- **Automotive:** Tata Motors, Mahindra, Maruti Suzuki, Hyundai, Toyota, Mercedes-Benz, BMW, Volkswagen, Bosch, Continental, Valeo, ZF, Volvo, Ford, General Motors
- **Aerospace & Aviation:** Airbus, Boeing, Rolls-Royce, Safran, GE Aerospace, Honeywell, Collins Aerospace, Thales, HAL, BEL, ISRO
- **Energy & Oil & Gas:** Reliance Industries, Shell, ExxonMobil, Siemens Energy, ABB, Schneider Electric, L&T, BHEL, ONGC, BP, SLB
- **Engineering & Manufacturing:** Siemens, Caterpillar, Cummins, John Deere, Emerson, Danfoss, Johnson Controls, Eaton, Hitachi, Mitsubishi Heavy Industries, GE Vernova

Plus **17 additional verified global leaders** discovered via public ATS APIs (SpaceX, Rocket Lab, Relativity Space, Anduril Industries, Northrop Grumman, Vast, Astranis, Lucid Motors, Waymo, Zoox, Nuro, Motional, Figure AI, Redwood Materials, Oklo, Sila, Arbeitnow).
