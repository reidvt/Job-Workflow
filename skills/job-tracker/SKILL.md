---
name: job-tracker
description: Maintain the single-source-of-truth job application tracker. Reads and writes rows in the Google Sheet or local .xlsx; updates statuses; produces weekly summaries and follow-up reminders. Use when the user asks "what's in my pipeline," "update status of X to applied," "which jobs are stale," or "summarize this week."
---

# Job Tracker

## Storage

One row per job application. Two supported backends:

- **Google Sheets** via gsheets MCP (preferred — accessible from phone)
- **Local xlsx** at `~/job-search/tracker.xlsx` via the `xlsx` skill

Ask on first use which the user wants. Persist the choice to `~/job-search/.tracker-backend`.

## Schema

| Column | Type | Notes |
|---|---|---|
| job_id | string | hash of url |
| date_added | date | auto |
| date_applied | date | null until applied |
| company | string | |
| role | string | |
| location | string | |
| url | string | |
| source | enum | linkedin/indeed/handshake/direct/referral |
| match_score | int | 0–100 from n8n AI agent |
| match_reasoning | string | one sentence |
| status | enum | NEW, SHORTLISTED, TAILORED, OUTREACH_SENT, APPLIED, INTERVIEWING, OFFER, REJECTED, WITHDRAWN, GHOSTED |
| last_action | date | auto-updated on any status change |
| contacts | string | semicolon-separated names |
| outreach_status | enum | NONE, DRAFTED, SENT, REPLIED |
| next_action | string | free text |
| notes | string | free text |

## Core operations

### add-job
Appends a row. If the `url` already exists, say so — do not duplicate.

### update-status
```
update-status <job_id or company+role> <new_status>
```
Changes `status`, sets `last_action` to today. If moving to APPLIED, set `date_applied`.

### stale-jobs
List jobs where `status ∈ {APPLIED, OUTREACH_SENT}` AND `last_action > 7 days ago`. Suggest follow-up actions.

### weekly-summary
For the last 7 days, output:
- # jobs added, shortlisted, applied, interviewing
- response rate (applied → interviewing)
- time in each status bucket
- top companies in pipeline by match score
- 3 recommendations for next week (e.g., "5 jobs stuck in TAILORED — apply them or drop them")

### pipeline-view
Show current pipeline grouped by status, one line per job:
```
INTERVIEWING (2)
  Anthropic / Security Engineer — last action 3 days ago
  Snowflake / Detection Engineer — last action 1 day ago
APPLIED (8)
  ...
OUTREACH_SENT (3)
  ...
```

## Integration with other skills

When `resume-tailor` finishes: auto-update row status to `TAILORED`.
When `outreach-drafter` creates drafts: update `outreach_status = DRAFTED`.
When `application-prep` completes: remind user to flip status to `APPLIED` after they actually submit.

## Rules

- **Never change status silently.** If the user says "I applied to Snowflake," confirm match before updating ("updating Snowflake / Detection Engineer from TAILORED to APPLIED — correct?").
- **Never delete rows.** Withdrawn/rejected jobs stay for reference and interview learnings.
- **Flag data you synthesized.** If match_reasoning was written by the n8n agent months ago and the role might have changed, say so.

## Example session

User: `what's stale?`

You: query tracker → filter → respond:
> 3 stale jobs (applied > 7 days ago, no response):
> - **Snowflake / Detection Engineer** — applied Apr 10, referral from Maya. Suggest: polite 1-line follow-up to Maya asking if she's heard anything.
> - **Databricks / Security Intern → FT** — applied Apr 8, no contacts. Suggest: find a Databricks engineer to reach out to (use outreach-drafter).
> - **Palantir / Forward Deployed Engineer (Security)** — applied Apr 9, recruiter is Jordan. Suggest: standard 1-week recruiter follow-up; I can draft it.
