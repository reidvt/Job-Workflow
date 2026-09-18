# Job Workflow — Pipeline Status
_Last updated: 2026-09-17_

---

## Overview

Full end-to-end automated job search system across two top-level modules and shared tooling.

```
job-workflow/
├── scripts/         ← Scraping, scoring, and outreach pipeline
├── autoapply/       ← Browser-automation auto-apply bot
├── n8n/             ← Legacy n8n webhook workflow (job discovery)
├── job-search/      ← Personal data: resume, tracker, tailored apps
├── .claude/         ← Claude skills
└── state/           ← Runtime state (gitignored)
```

---

## Module 1 — Scrape & Score Pipeline (`scripts/`)

The original pipeline: find jobs, score them with Claude, write to tracker.

| Script | Status | Function |
|---|---|---|
| `scrape_jobs.py` | ✅ Active | Scrapes Indeed, LinkedIn, Google Jobs via `python-jobspy`. Supports `--handshake` flag for manual CSV import. |
| `score_jobs.py` | ✅ Active | Scores each job against `master-resume.md` using Claude Haiku. Filters below `min_score` (72). |
| `run_pipeline.py` | ✅ Active | Orchestrates scrape → score → write in one command. Supports `--mock` for dry runs. |
| `contact_discovery.py` | ✅ Active | Queries Apollo.io API for recruiters/hiring managers at companies in `tracker.csv`. Writes `contacts` + `outreach_status` columns. Scheduled via `setup-contact-discovery-task.ps1`. |
| `md_to_docx.py` | ✅ Active | Converts markdown resume to `.docx` for applications that require Word format. |
| `bootstrap.ps1` / `.sh` | ✅ Setup | One-time setup scripts for Windows and Mac/Linux. Creates `.venv`, installs deps. |
| `setup-apollo-mcp.ps1` | ✅ Setup | Installs the Apollo MCP server for Claude-side contact lookup. |
| `setup-contact-discovery-task.ps1` | ✅ Setup | Registers a Windows scheduled task to run contact discovery automatically. |
| `run_contact_discovery.ps1` | ✅ Active | Wrapper to run `contact_discovery.py` from PowerShell with correct venv. |

**Config:** `config.yaml` (root) — queries, locations, scoring model, output paths.

**Key data files (gitignored):**
- `job-search/tracker.csv` — master job list with scores, contacts, outreach status
- `job-search/.seen-jobs.json` — deduplication state
- `job-search/master-resume.md` — resume fed to scorer

---

## Module 2 — Autoapply Bot (`autoapply/`)

Playwright-based browser automation that logs in and submits job applications.

| File | Status | Function |
|---|---|---|
| `main.py` | ✅ Active | CLI entry point. Args: `--platform [linkedin\|indeed\|both]`, `--dry-run`, `--schedule`, `--stats`. Runs daily at 9am and 1pm via `--schedule`. |
| `config.py` | ✅ Active | Loads all settings from `autoapply/.env`: credentials, job titles, locations, max apps/run, delay timing, headless mode. |
| `bot/browser.py` | ✅ Active | Playwright browser init with stealth settings, human-like typing and delays. |
| `bot/linkedin.py` | ✅ Active | LinkedIn Easy Apply automation: login, job search, multi-step form handler, answer common questions from `profile.json`. |
| `bot/indeed.py` | ✅ Active | Indeed apply automation: reads `data/job_queue.json`, handles Indeed Smart Apply multi-step flow, uploads resume, fills phone/cover letter/dropdowns. |
| `scripts/build_queue.py` | ✅ Active | Builds `data/job_queue.json` from tracker.csv (scored jobs). Run before `main.py --platform indeed`. |
| `scripts/manual_login_indeed.py` | ✅ Active | Opens Indeed in browser for manual login session — saves cookies so the bot can reuse them. |
| `db/models.py` | ✅ Active | SQLite DB (`data/applications.db`). Tracks every application: platform, company, title, URL, status, salary, timestamps. Prevents duplicate applies. |
| `dashboard/app.py` | ✅ Active | Flask dashboard (port 5000) — view application stats and history. |
| `SETUP.md` | ✅ Docs | Full setup guide for the autoapply module. |

**Key data files (gitignored):**
- `autoapply/data/profile.json` — personal info fed to application forms (name, phone, resume path, cover letter, common Q&A)
- `autoapply/data/applications.db` — SQLite application log
- `autoapply/data/job_queue.json` — queue built by `build_queue.py`
- `autoapply/logs/` — per-run log files
- `autoapply/.env` — LinkedIn/Indeed credentials

---

## Module 3 — Outreach (`scripts/contact_discovery.py`)

Runs as a scheduled task after each scrape cycle.

**Flow:**
1. Reads `tracker.csv` — finds rows where `outreach_status` is blank and `contacts` is empty
2. Skips EXPIRED / REJECTED / WITHDRAWN jobs
3. Queries Apollo.io for Recruiters, Talent Acquisition, Hiring Managers at each company (up to 5 contacts/company)
4. Writes `contacts` column: `Name (Title) <email> | linkedin_url; ...`
5. Sets `outreach_status` → `DISCOVERED` or `NOT_FOUND`

**Triggers:** Windows Scheduled Task (via `setup-contact-discovery-task.ps1`) or manual via `run_contact_discovery.ps1`.

**Needs:** `APOLLO_IO_API_KEY` in `scripts/.env`.

---

## Module 4 — n8n Webhook (`n8n/`)

| File | Status | Function |
|---|---|---|
| `job-discovery-workflow.json` | ⚠️ Legacy | Original n8n workflow for job discovery via webhook. Superseded by the `scripts/` scraping pipeline but kept for reference. |

---

## Gitignore Coverage (as of 2026-09-17)

| Category | Ignored Patterns |
|---|---|
| Credentials | `.env`, `.env.*`, `*.key`, `*.pem`, `credentials.json`, `token.json`, `apollo_key*`, `oauth_token*` |
| Resume & personal | `*.pdf`, `job-search/master-resume.md`, `job-search/tailored/` |
| Personal notes | `achievements.md`, `company-notes.md`, `preferences.md`, `target-roles.md` |
| Pipeline data | `tracker.csv`, `.seen-jobs.json`, `handshake_jobs.csv`, `contact_discovery.log` |
| Runtime artifacts | `*.pyc`, `__pycache__/`, `state/`, `scripts/.venv/`, `*.log`, `.DS_Store` |

---

## Quick Command Reference

```bash
# Full pipeline run
python scripts/run_pipeline.py

# Contact discovery (outreach prep)
python scripts/contact_discovery.py --limit 20

# Auto-apply (Indeed)
python autoapply/scripts/build_queue.py
python autoapply/main.py --platform indeed

# Auto-apply (LinkedIn)
python autoapply/main.py --platform linkedin

# Dry run (no submissions)
python autoapply/main.py --dry-run

# Application stats
python autoapply/main.py --stats

# Dashboard
python autoapply/dashboard/app.py  # → localhost:5000
```
