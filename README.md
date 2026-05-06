# Job Search Automation Workflow — Starter Kit

Everything you need to stand up a human-in-the-loop job search pipeline using Claude Cowork, n8n, and a handful of MCP servers.

## What's in this bundle

```
.
├── SETUP-GUIDE.md                           ← start here, read end to end
├── README.md                                ← this file
├── skills/
│   ├── resume-tailor/SKILL.md               ← JD → tailored .docx + cover letter
│   ├── outreach-drafter/SKILL.md            ← Apollo + Hunter + Gmail drafts
│   ├── job-tracker/SKILL.md                 ← pipeline CRUD + weekly summary
│   └── application-prep/SKILL.md            ← pre-answers ATS essay fields
└── n8n/
    ├── job-discovery-workflow.json          ← import into n8n
    └── .env.example                         ← copy to .env
```

## Quick start (tl;dr)

1. Read `SETUP-GUIDE.md` — the full rationale and step-by-step lives there.
2. Create accounts: Apify, Apollo.io (free), Hunter.io (free), RapidAPI (free tier of JSearch).
3. Install Simplify Copilot Chrome extension.
4. Self-host n8n on a €3.79/mo Hetzner VPS (Docker Compose snippet in the guide) or use n8n Cloud ($20/mo).
5. Import `n8n/job-discovery-workflow.json`, plug in env vars, point it at a Google Sheet you control.
6. Copy `skills/*` into `~/.claude/skills/`.
7. Configure the four MCP servers in your Cowork config: Apify, Apollo, Gmail, Google Sheets.
8. Run the n8n workflow once manually, verify rows, then flip on the daily cron.

## The rule you must not break

Do not log your personal LinkedIn, Indeed, or Handshake account into any scraper. Every data-fetch path here uses either a public guest endpoint, an aggregator API, or a scraper that runs on a cloud provider's IPs — never yours. This keeps your accounts safe and you on the right side of each platform's ToS.

## Cost

Self-hosted path: ~$29–34/mo (mostly the Claude Pro subscription you probably already have).
Managed path: ~$99/mo.

## Questions

Open Cowork and paste any section of `SETUP-GUIDE.md` — the same assistant that wrote it can expand or adapt any step.
