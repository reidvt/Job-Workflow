# Job Search Automation Workflow — Full Setup Guide

**For:** A senior ML / cybersecurity major targeting entry-level roles
**Mode:** Human-in-the-loop (automation drafts, you approve)
**Stack:** Claude Cowork + Claude Code skills + n8n (hybrid self-hosted/cloud) + MCP servers + Chrome autofill
**Target time to set up:** 3–5 hours
**Monthly cost (lean):** ~$5–15 self-hosted, ~$30–50 fully managed

---

## 1. What you are building

A pipeline that runs every morning and does the following:

```
 ┌─ DISCOVERY ───────────────────────┐
 │ n8n schedule → Apify/RapidAPI     │
 │ actors → LinkedIn, Indeed, Dice,  │
 │ Wellfound, CyberSecJobs           │
 │ (Handshake = manual, see §7)      │
 └──────────────┬────────────────────┘
                │ new jobs JSON
                ▼
 ┌─ SCORING & FILTERING ─────────────┐
 │ Claude (via n8n AI Agent node)    │
 │ scores each job vs. your master   │
 │ resume → keeps top N              │
 └──────────────┬────────────────────┘
                │ shortlisted jobs
                ▼
 ┌─ TRACKING ────────────────────────┐
 │ Google Sheets / Airtable row per  │
 │ job: status, match %, notes       │
 └──────────────┬────────────────────┘
                │ you open Cowork
                ▼
 ┌─ TAILORING (Claude Cowork) ───────┐
 │ resume-tailor skill → ATS-tuned   │
 │ .docx + cover letter              │
 └──────────────┬────────────────────┘
                │
                ▼
 ┌─ CONTACT DISCOVERY ───────────────┐
 │ Apollo.io MCP + Hunter.io → find  │
 │ recruiters/engineers at company   │
 └──────────────┬────────────────────┘
                │
                ▼
 ┌─ OUTREACH DRAFTING ───────────────┐
 │ outreach-drafter skill → personal │
 │ DM + follow-up email              │
 │ Gmail MCP sends after you approve │
 └──────────────┬────────────────────┘
                │
                ▼
 ┌─ APPLICATION SUBMISSION ──────────┐
 │ Simplify.jobs Chrome ext autofill │
 │ + Claude in Chrome for hard forms │
 │ application-prep skill answers Qs │
 └───────────────────────────────────┘
```

---

## 2. Legal / ToS reality check (read this first)

Before you build anything, internalize the rules. Violating them gets accounts banned and, in LinkedIn's case, can result in civil liability (see hiQ v. LinkedIn settlement — hiQ paid damages and destroyed scraped data).

**LinkedIn:** The 9th Circuit reaffirmed in 2022 that scraping *publicly accessible* data does not violate the CFAA. But anything behind a login counts as bypassing a technical barrier, and LinkedIn's User Agreement still prohibits automation. Practical rule: use only actors/APIs that hit the unauthenticated, Google-indexable guest view. Do *not* log your personal account into a scraper or connect-automation tool — accounts get restricted fast.

**Indeed:** The public Publisher API was deprecated. No official API. Third-party scrapers exist and the data is technically public, but read Indeed's ToS — you are on shakier ground than LinkedIn public data. Prefer RSS and RapidAPI aggregators.

**Handshake:** Explicitly prohibits bulk collection and scraping in its ToS. The EDU API is only available to career services offices. **Do not automate Handshake.** Use it manually, copy interesting JDs, and pipe them into the Claude tailoring flow (see §7).

**Outreach messages:** CAN-SPAM applies to cold email — include real identity, don't fake headers, include an unsubscribe mechanism if you use templates at scale. LinkedIn InMail/connect rate limits exist for a reason; stay under ~20 personalized connects/day from a warm account.

**One-line policy:** Scrape the front door (public pages, RSS, guest endpoints). Never log in with your account on an automation. Always have a human press "send."

---

## 3. Prerequisites / accounts to create

Create these before you start (most have free tiers):

| Service | Purpose | Free tier | Paid if you need more |
|---|---|---|---|
| **Claude** (claude.ai / Cowork) | Brain of the system; runs skills | Pro plan recommended | $20/mo Pro |
| **n8n** (self-hosted or cloud) | Orchestration | Free Community edition self-hosted | $20/mo Starter cloud |
| **Apify** | LinkedIn/Indeed actors | $5/mo credits free | pay-as-you-go |
| **RapidAPI** | Aggregated job APIs (JSearch) | Free tier: 200 req/mo | ~$10/mo basic |
| **Apollo.io** | Recruiter/contact discovery | 100 credits/mo + 1,200/yr email credits | $49/user/mo |
| **Hunter.io** | Email finder/verifier | 50 searches/mo | $34/mo Starter |
| **Google Workspace** | Gmail MCP + Sheets tracker | Free Google account works | — |
| **Simplify.jobs** | Chrome autofill extension | Free | $39.99/mo Pro |
| **Hetzner / Render** | VPS to host n8n | Render free (sleeps) | Hetzner CX22 €3.79/mo |

**Optional later:** Airtable (nicer than Sheets), Clay.com (enrichment), JobRight.ai (alternative to Simplify).

---

## 4. Architecture decisions (why these tools)

**Why n8n, not Zapier or Make?**
Self-hostable for free, no per-task charges, has a native AI Agent node that speaks to Claude and MCP servers, and can trigger on cron. Zapier/Make would cost $30+/mo once you have several workflows.

**Why Apify for LinkedIn scraping?**
Community-built LinkedIn MCP servers (like `stickerdaniel/linkedin-mcp-server`) work but use browser automation that risks your login. Apify runs the scrape on their cloud IPs against LinkedIn's public guest endpoint, so your account is never touched. Pay-as-you-go stays under $20/mo for a typical job search.

**Why Apollo over RocketReach?**
Apollo's free tier (100 credits/mo + ~1,200 email credits annually) is enough to find 3–5 contacts at each of the 20–30 companies you'll seriously target. RocketReach has no persistent free plan and starts at $53/mo. Hunter.io fills gaps for email verification.

**Why Simplify.jobs for autofill, not pure Claude in Chrome?**
Simplify is a battle-tested Chrome extension that knows the field mappings for 100+ ATS platforms (Workday, Greenhouse, Lever, iCIMS, Taleo) and is free. Use Claude in Chrome only for the weird custom forms Simplify misses, or for the essay-style questions ("Why do you want to work here?").

**Why keep human-in-the-loop for outreach?**
Personalized LinkedIn messages get ~3x the reply rate of templated ones. Automation drafts, you approve in 10 seconds. Also keeps you out of LinkedIn jail.

---

## 5. Setup — Part A: Claude Cowork skills (30 min)

Drop the four starter skills in `~/.claude/skills/` (or wherever Cowork reads skills from on your OS — check `claude /help` if unsure). Skills in this bundle:

- `resume-tailor/` — reads job description + master resume, produces ATS-tuned `.docx`
- `outreach-drafter/` — writes LinkedIn connect note + follow-up email
- `job-tracker/` — appends rows to your tracking sheet (calls Google Sheets MCP)
- `application-prep/` — pre-answers common app questions ("Why us?" "Salary?")

All four skill files are in the `skills/` folder next to this guide. Copy them in:

```bash
# macOS / Linux
cp -r ./skills/* ~/.claude/skills/

# Windows (PowerShell)
Copy-Item -Recurse .\skills\* $env:USERPROFILE\.claude\skills\
```

Restart Cowork. You should see them listed in `/help` or the skills picker.

### Master resume setup

Put your master resume at `~/Documents/job-search/master-resume.md` in plain markdown (not a locked .docx). The `resume-tailor` skill expects markdown because it's easier for Claude to restructure. Export to .docx as a final step using the `docx` skill Cowork already has.

Also put these reference files in the same folder (the skill reads them):

- `master-resume.md` — your base resume, everything you've ever done
- `achievements.md` — bullet points you *could* add per job: projects, CTF placements, coursework, research
- `target-roles.md` — one-liner per role type you apply to: "ML engineer (CV/NLP)", "Security engineer (SOC/detection)", "Security researcher"
- `company-notes.md` — running notes on places you've researched

---

## 6. Setup — Part B: MCP servers (45 min)

You'll connect four MCP servers to Claude Cowork. Add each to your Cowork MCP config (it is a JSON config usually at `~/.claude.json` or accessible via the Cowork settings UI → MCP).

### 6a. Apify MCP (job scraping)

The Apify MCP lets Claude invoke any of 20,000+ Apify actors on demand. Useful for one-off scrapes ("show me all SOC analyst postings in Boston from last 48 hours"). The scheduled bulk scraping runs from n8n, not here.

```json
{
  "mcpServers": {
    "apify": {
      "url": "https://mcp.apify.com",
      "transport": "http",
      "headers": {
        "Authorization": "Bearer YOUR_APIFY_TOKEN"
      }
    }
  }
}
```

Get your token at Apify Console → Settings → Integrations. Note: Apify is dropping SSE in favor of Streamable HTTP — use the URL above, not the old SSE endpoint.

### 6b. Apollo.io MCP (contact discovery)

Community-built. The popular one is `lkm1developer/apollo-io-mcp-server`. Install locally:

```bash
git clone https://github.com/AgentX-ai/apollo-io-mcp-server.git ~/mcp/apollo-io
cd ~/mcp/apollo-io && pip install -e . --break-system-packages
```

Then add to Cowork config:

```json
{
  "mcpServers": {
    "apollo": {
      "command": "python",
      "args": ["-m", "apollo_io_mcp_server"],
      "env": {
        "APOLLO_API_KEY": "YOUR_APOLLO_KEY"
      }
    }
  }
}
```

### 6c. Gmail MCP (outreach sending)

You already have the `plugin_engineering_gmail` MCP available in this session. Use it. Run `/authenticate` in Cowork the first time to OAuth into your Gmail. The `outreach-drafter` skill calls this MCP to create drafts (not auto-send — you review in Gmail, then click send).

### 6d. Google Sheets / Filesystem MCP (tracking)

Use the already-installed filesystem MCP to read/write `job-tracker.xlsx` or `.csv` locally, or install the official Google Sheets MCP:

```bash
# using the reference servers
npm install -g @modelcontextprotocol/server-gsheets
```

Config:

```json
{
  "mcpServers": {
    "gsheets": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-gsheets"],
      "env": {
        "GOOGLE_APPLICATION_CREDENTIALS": "/path/to/service-account.json",
        "GOOGLE_SHEETS_ID": "YOUR_SHEET_ID"
      }
    }
  }
}
```

(If you'd rather keep it dead simple, skip gsheets and let the `job-tracker` skill write a local `.xlsx` with the `xlsx` skill you already have.)

---

## 7. Setup — Part C: n8n (60–90 min)

### 7a. Install n8n

**Cheapest path: self-host on Hetzner CX22 (€3.79/mo).** Rough instructions:

```bash
# SSH into your fresh Ubuntu 24.04 VPS
sudo apt update && sudo apt install -y docker.io docker-compose
mkdir ~/n8n && cd ~/n8n
```

Create `docker-compose.yml`:

```yaml
services:
  n8n:
    image: n8nio/n8n:latest
    restart: always
    ports:
      - "5678:5678"
    environment:
      - N8N_HOST=jobs.yourdomain.com
      - N8N_PROTOCOL=https
      - N8N_PORT=5678
      - WEBHOOK_URL=https://jobs.yourdomain.com/
      - N8N_ENCRYPTION_KEY=generate-32-char-random-string-here
      - N8N_BASIC_AUTH_ACTIVE=true
      - N8N_BASIC_AUTH_USER=admin
      - N8N_BASIC_AUTH_PASSWORD=STRONG_PASSWORD_HERE
    volumes:
      - ./data:/home/node/.n8n
  caddy:
    image: caddy:latest
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile
      - caddy_data:/data
volumes:
  caddy_data:
```

Caddyfile (one line):
```
jobs.yourdomain.com { reverse_proxy n8n:5678 }
```

Then `docker compose up -d`. Point a subdomain at your VPS IP and you're running.

**No-infra path:** Sign up for n8n Cloud Starter — $20/mo, zero setup. Worth it if your time is worth more than $20/mo.

**Free-ish path:** Render's free tier with a Docker deploy. Sleeps after 15 min of inactivity, but a keep-alive cron can handle that. Not recommended for scheduled workflows that must fire on time.

### 7b. Import the starter workflow

In the `n8n/` folder next to this guide there is `job-discovery-workflow.json`. Import it:

1. n8n UI → top-right menu → Import from File
2. Select `job-discovery-workflow.json`
3. Fill in credentials as prompted (Apify API key, Google Sheets OAuth, Anthropic API key)

The workflow does this on a cron schedule (default: 6 AM daily):

1. **Schedule Trigger** fires.
2. Loops over a list of search queries you define (e.g., `["security engineer entry level", "SOC analyst", "ML engineer new grad", "vulnerability researcher"]`).
3. For each query, calls **Apify actor `bebity/linkedin-jobs-scraper`** (public guest endpoint, no login) and **`hasdata/indeed-scraper`** via their HTTP APIs.
4. Also pulls **RapidAPI JSearch** as a fallback aggregator.
5. Deduplicates by job URL against Google Sheets.
6. Sends each new job to the **AI Agent node** configured with Claude Sonnet. The agent uses your master resume (loaded from Google Drive or pasted into a Set node) to score the job 0–100 and return a one-paragraph explanation.
7. Writes rows scoring ≥ 70 to Google Sheets with columns: `job_id, posted, company, title, location, url, match_score, match_reasoning, status=NEW, date_added`.
8. Sends you a Slack/email/Telegram digest (pick one) of the new shortlist.

You will open Cowork in the morning, look at the sheet, and work the top few jobs through the tailoring → outreach → application pipeline.

### 7c. Handshake workaround (no automation)

Since Handshake's ToS prohibits scraping and their EDU API is career-services-only, treat it as a *source of manual leads*. When you see a Handshake posting you like:

1. Copy the job description.
2. Open Cowork and say: `use the resume-tailor skill on this JD — paste — and the company is X`.
3. The rest of the pipeline works normally (Apollo lookup, outreach, application prep).

That's it. No scraping needed.

---

## 8. Setup — Part D: Chrome autofill + Claude in Chrome (15 min)

1. Install **Simplify Copilot** from the Chrome Web Store.
2. Fill your profile *once* — personal info, work eligibility, EEOC, links to resume/portfolio/GitHub.
3. Install **Claude in Chrome** (if you have access) and pin it.
4. When applying:
   - Simplify handles 80% of fields (name, email, ATS-standard questions).
   - Open Claude in Chrome for the essay fields. Invoke the `application-prep` skill: it has your tailored resume + research notes in context and drafts answers for "Why us," "Why this role," "Salary expectation," "Tell us about a project."
   - You read, tweak, submit.

**If Simplify misses a field pattern:** right-click → inspect element → tell Claude in Chrome "fill this `<input name='xyz'>` with [value]". It handles the DOM operation directly.

---

## 9. Daily workflow (what you actually do)

**6:00 AM** — n8n fires, shortlist lands in Google Sheet, digest hits your inbox.

**Morning, 30 min** — In Cowork:

```
Open the job tracker. For the 5 highest-scoring new jobs,
 (1) use resume-tailor to produce a tailored .docx,
 (2) use outreach-drafter to find 2 contacts at each via Apollo and draft
     a LinkedIn connect note + a referral-request email, leaving them as
     Gmail drafts for my review,
 (3) update the tracker status to READY_TO_APPLY.
```

**Evening, 45 min** — Submit the apps. Simplify + application-prep skill. Send any pending Gmail drafts after a final read-through.

**Weekly (Sunday)** — In Cowork:

```
Review the tracker. For jobs in APPLIED more than 7 days with no response,
draft polite follow-ups. For jobs in INTERVIEWING, summarize the research
I have on the company and generate likely interview questions for this
role.
```

---

## 10. Cost estimate

**Minimum viable (self-host path):**

| Item | Monthly |
|---|---|
| Hetzner CX22 VPS (n8n) | €3.79 (~$4) |
| Claude Pro | $20 |
| Apify pay-as-you-go | $5–10 |
| Apollo free tier | $0 |
| Hunter free tier | $0 |
| Simplify free | $0 |
| **Total** | **~$29–34/mo** |

**Managed path:**

| Item | Monthly |
|---|---|
| n8n Cloud Starter | $20 |
| Claude Pro | $20 |
| Apify | $10 |
| Apollo Basic | $49 |
| **Total** | **~$99/mo** |

For a ~4-month job search, the self-host path costs you a tank of gas. Do it.

---

## 11. Risks / what will break

- **LinkedIn cat-and-mouse.** Actors break when LinkedIn changes markup. Apify maintains theirs, but expect a 1–3 day outage a couple times a year. Have a backup query via RapidAPI JSearch.
- **Apollo data quality.** Apollo emails are ~60–70% accurate for engineers at mid-size companies; worse at startups. Always verify via Hunter before cold-emailing.
- **ATS over-tailoring.** If you match the JD verbatim, ATS will score you high but humans will smell it. Keep the tailoring to re-ordering bullets and adjusting 3–5 keywords, not rewriting. The `resume-tailor` skill is tuned for this but lean on the "review diff" step.
- **InMail rate limits.** Keep LinkedIn outreach under ~15 personalized connects/day. The Gmail path is safer for volume.
- **Hallucinated contacts.** Claude will occasionally suggest a "recruiter" who doesn't work there anymore. Always check the profile URL before messaging.
- **Your own ToS exposure.** You have *personal* legal exposure if you scrape Handshake with your university login. Don't.

---

## 12. Extensions (once the basics work)

- **Calendly-style interview scheduler** — add the `plugin_engineering_google-calendar` MCP so Claude can offer times when recruiters reply.
- **Company research briefer** — n8n subworkflow that uses Tavily or Perplexity API to generate a 1-pager on each shortlisted company, saved to Drive.
- **Post-interview debrief** — Cowork skill that captures what you remember, scores your performance vs. the role's key competencies, and drafts a thank-you email.
- **CTF / portfolio autopublisher** — when you solve a CTF challenge, a skill updates your GitHub README and adds a bullet to `achievements.md` so the next tailoring has fresh material.
- **GitHub Actions integration** — mirror `master-resume.md` to a public GitHub repo and auto-publish to your website on push.

---

## 13. Quick reference — file layout

```
~/job-search/
├── master-resume.md           # single source of truth
├── achievements.md            # projects, CTFs, coursework
├── target-roles.md            # role targets
├── company-notes.md           # running company research
├── tailored/
│   ├── Snowflake-SOC-Analyst/
│   │   ├── resume.docx
│   │   ├── cover-letter.md
│   │   └── outreach.md
│   └── ...
└── tracker.xlsx               # or Google Sheet

~/.claude/skills/
├── resume-tailor/SKILL.md
├── outreach-drafter/SKILL.md
├── job-tracker/SKILL.md
└── application-prep/SKILL.md

~/n8n/
├── docker-compose.yml
├── Caddyfile
└── data/                      # n8n's persisted workflows/creds
```

---

## 14. First-day checklist

- [ ] Create accounts: Apify, Apollo.io, Hunter.io, RapidAPI
- [ ] Stand up n8n (VPS or Cloud)
- [ ] Generate master-resume.md from your current resume
- [ ] Copy the four skill folders into `~/.claude/skills/`
- [ ] Wire up the four MCPs in Cowork's config
- [ ] Import `job-discovery-workflow.json` into n8n
- [ ] Fill the search-queries Set node with *your* target titles
- [ ] Install Simplify Copilot
- [ ] Run the workflow once manually; verify rows land in the sheet
- [ ] In Cowork, test: `use resume-tailor on this JD [paste] — my master resume is at ~/job-search/master-resume.md`
- [ ] Tailor and submit *one* real application end-to-end before scheduling daily

Once the end-to-end works once, turn on the cron.

---

*Built for a CS senior who knows Docker and doesn't need his hand held on HTTP. If any step is unclear, open Cowork and paste that section — it can expand any part of this guide.*
