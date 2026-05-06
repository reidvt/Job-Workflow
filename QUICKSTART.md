# QUICKSTART — from zero to running pipeline in 30 minutes

You are on Windows (Cowork stored this session under `C:\Users\reidv\...`), so this guide is Windows-first. Linux/macOS alternatives are noted inline.

## Step 1 — Put the project somewhere permanent (2 min)

Move the `job-workflow` folder out of the Cowork outputs directory into your permanent workspace:

```powershell
# PowerShell — adjust source if Cowork put it elsewhere
$src = "$env:USERPROFILE\Documents\Cowork-outputs\job-workflow"   # or wherever
$dst = "$env:USERPROFILE\job-workflow"
Move-Item $src $dst
cd $dst
```

## Step 2 — Install Python if you don't have it (5 min)

Open PowerShell and check:

```powershell
python --version
```

If it's missing or < 3.11, install from <https://www.python.org/downloads/> — **check "Add Python to PATH"** on the first install screen. Reopen PowerShell after.

## Step 3 — Run bootstrap (2 min)

From the `job-workflow` folder:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\bootstrap.ps1
```

This does five things:
1. Makes `~/job-search/` with stub files (`master-resume.md`, `achievements.md`, etc.)
2. Creates a Python venv at `scripts\.venv`
3. Installs deps (anthropic, requests, PyYAML, python-dotenv)
4. Copies `scripts\.env.example` to `scripts\.env`
5. Copies all five skills into `%USERPROFILE%\.claude\skills\`

## Step 4 — Fill in API keys (5 min)

Open `scripts\.env` and fill:

| Key | Get it from | Free tier? |
|---|---|---|
| `APIFY_TOKEN` | <https://console.apify.com/settings/integrations> | $5/mo credits |
| `RAPIDAPI_KEY` | Subscribe to [JSearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) | 200 req/mo |
| `ANTHROPIC_API_KEY` | <https://console.anthropic.com/settings/keys> | Pay-as-you-go; ~$0.15/day |

> **Note:** `RAPIDAPI_KEY` / JSearch is currently disabled in `config.yaml` (`jsearch.enabled: false`). LinkedIn via Apify is the only active source. To enable JSearch later, get a RapidAPI key, add it to `.env`, and flip `jsearch.enabled: true` in `config.yaml`.

You can leave the GMAIL lines blank for now; the default `digest_mode: stdout` prints to the terminal and doesn't need email.

## Step 5 — Replace the placeholder resume (5 min)

Open `%USERPROFILE%\job-search\master-resume.md` (Notepad, VS Code, whatever) and paste your actual resume in markdown. If you only have a .docx, open it in Cowork and say: `convert my resume at <path> to markdown and save it to ~/job-search/master-resume.md`.

## Step 6 — Mock test (1 min)

Verify the plumbing before burning API credits:

```powershell
scripts\.venv\Scripts\python.exe scripts\run_pipeline.py --mock
```

Expected output (you saw this in the session):

```
=== pipeline starting (mock=True) ===
scrape total new jobs this run: 2
score:  82  ExampleCorp                       SOC Analyst — New Grad
score:  18  MegaBank                          Senior Principal Security Architect
score: kept 1 / 2 jobs (min_score=70)
=== pipeline done — 2 new, 1 kept ===

...digest block showing the one kept job...
```

If that worked, the scripts are healthy.

## Step 7 — Real run (2 min, costs ~$0.20)

```powershell
scripts\.venv\Scripts\python.exe scripts\run_pipeline.py
```

First real run takes 2–5 minutes because it's hitting Apify and scoring ~50–100 jobs. Check `%USERPROFILE%\job-search\tracker.csv` — it should have new rows.

If something fails, the log at `%USERPROFILE%\job-search\pipeline.log` has the details.

## Step 8 — Schedule it (pick ONE of the three)

### Option A — Cowork scheduled task (easiest, requires Cowork to be running)

In Cowork, say:

> Schedule a daily task at 6:30 AM: `run-job-pipeline`. Use the skill I installed.

Or use the scheduled-tasks MCP directly (Cowork understands this verbatim):

> Create a scheduled task with `taskId: daily-job-pipeline`, cron `30 6 * * *`, prompt: "Run the `run-job-pipeline` skill. When it finishes, send me the digest as a notification with the top 3 matches." Description: "Daily job scrape + score".

Runs only when Cowork is open. For a laptop that's not always on, use B or C.

### Option B — Windows Task Scheduler (runs even without Cowork)

```powershell
# Run this once from the job-workflow folder, as your user.
$python = "$PWD\scripts\.venv\Scripts\python.exe"
$script = "$PWD\scripts\run_pipeline.py"

$action  = New-ScheduledTaskAction -Execute $python -Argument "`"$script`"" `
           -WorkingDirectory "$PWD"
$trigger = New-ScheduledTaskTrigger -Daily -At 6:30AM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable
Register-ScheduledTask -TaskName "JobPipeline" -Action $action -Trigger $trigger `
    -Settings $settings -Description "Daily job scraping + scoring"
```

Verify: `Get-ScheduledTask -TaskName JobPipeline`. The log file will show runs.

**Linux / macOS equivalent** (cron):

```bash
# crontab -e
30 6 * * * cd $HOME/job-workflow && scripts/.venv/bin/python scripts/run_pipeline.py >/dev/null 2>&1
```

### Option C — n8n (for later, when you want it running in the cloud)

Import `n8n/job-discovery-workflow.json` into a hosted or self-hosted n8n. The Python pipeline is a faster starting point; n8n is worth the upgrade when you want Slack/Telegram/webhook triggers and a visual editor. See `SETUP-GUIDE.md` § 7.

## Step 9 — Use the Cowork agent daily

Open Cowork and say anything like:

- `Run my job pipeline` → invokes the `run-job-pipeline` skill
- `Show me what's new in the tracker` → `job-tracker` skill
- `Tailor my resume for the top 3 new matches` → `resume-tailor` skill, one per job
- `Find 3 contacts at <company> and draft outreach` → `outreach-drafter` skill
- `Help me fill out this application` + paste URL → `application-prep` skill
- `What's stale?` → `job-tracker` skill, stale-jobs action

## Cost check (real numbers)

| Item | Monthly at 5 runs/week, ~50 jobs/run |
|---|---|
| Apify | ~$3–8 (pay-as-you-go) |
| RapidAPI JSearch | $0 (free tier covers it) |
| Anthropic Haiku scoring | ~$2–5 |
| Anthropic (tailoring + outreach via Cowork) | covered by Pro subscription |
| **Total** | **~$5–13/mo** (assumes you already have Claude Pro) |

## Troubleshooting

**"No module named 'anthropic'"** — you ran `python` instead of `scripts\.venv\Scripts\python.exe`. Use the venv's Python or activate it: `scripts\.venv\Scripts\Activate.ps1`.

**"APIFY_TOKEN missing" or 0 jobs returned** — check `.env` was saved, not `.env.txt`. Windows Notepad sometimes adds `.txt`. Use VS Code.

**"Unexpected JSON decode error"** — the LinkedIn actor markup changed. Re-run with `--verbose`; if it persists for >24h, switch actor in `config.yaml` to `curious_coder/linkedin-jobs-search-scraper` or disable LinkedIn temporarily.

**"Scored 0 / 0 — tracker not updated"** — either all jobs were duplicates (check `~/job-search/.seen-jobs.json` — delete to reset) or the source returned nothing. Try loosening `max_age_hours` in `config.yaml` to 168.

**Scores all coming in as 0** — the scoring model returned text you can't parse. Re-run with `--verbose` to see the raw response, then tweak `SYSTEM_PROMPT` in `score_jobs.py` if needed.

**Anthropic rate limits** — unlikely at this volume, but if you hit them, switch `scoring_model` in `config.yaml` to `claude-haiku-4-5-20251001` (already the default) and lower `max_per_query` in `config.yaml`.

## What to build next (in order)

1. **Upgrade the digest** — flip `digest_mode: gmail` once you have an app password. Then the tracker + a daily email is your entire morning routine.
2. **Add Google Sheets sync** — replace the CSV with a live sheet so you can triage from your phone.
3. **Add Apollo.io MCP** — so `outreach-drafter` can actually pull contacts. See `SETUP-GUIDE.md` § 6b.
4. **Move n8n to Hetzner** — when you want the pipeline to run while your laptop is off, and when you want Slack/Telegram alerts.

---

**Reminder of the one rule:** Never point any of these scripts at a personal logged-in session of LinkedIn, Indeed, or Handshake. All scraping goes through Apify's IPs or RapidAPI's servers. If you add Handshake later, do it manually — copy the JD, say `tailor my resume for this JD` in Cowork, done.
