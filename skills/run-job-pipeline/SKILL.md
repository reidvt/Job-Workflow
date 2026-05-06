---
name: run-job-pipeline
description: Run the local job-search pipeline (scrape + score + digest) from inside Claude Cowork. Use when the user says "run the pipeline," "check for new jobs," "refresh my job list," "run my job search," or when triggered by a scheduled task.
---

# Run Job Pipeline

## What this does

Executes `scripts/run_pipeline.py` in the job-workflow repo. The pipeline:
1. Scrapes LinkedIn (via Apify) + Indeed/others (via RapidAPI JSearch) for new postings matching the queries in `config.yaml`.
2. Scores each new posting against `~/job-search/master-resume.md` using Claude Haiku.
3. Appends rows with score ≥ threshold to `~/job-search/tracker.csv`.
4. Returns a digest.

## Where the repo lives

Default: `~/job-workflow/` (the folder produced by the starter kit). If the user moved it, they'll say so — or read `~/.job-workflow-path` if present.

## How to invoke

### Windows (user's current OS)

```bash
cd %USERPROFILE%\job-workflow
scripts\.venv\Scripts\python.exe scripts\run_pipeline.py
```

### macOS / Linux

```bash
cd ~/job-workflow && scripts/.venv/bin/python scripts/run_pipeline.py
```

Use the Bash tool. Capture stdout (the digest block) and the log file (`~/job-search/pipeline.log`).

## Reporting back to the user

After the run finishes, respond with:

1. How many new jobs were found vs. scored above threshold.
2. The top 3–5 by match score, each as one bullet: `<score> — <Title> @ <Company> (<url>)`.
3. A one-line call to action: "Open the tracker and I'll tailor the top one," or "No new matches today — want me to loosen the query set?"

If the pipeline exits non-zero:
- Read the last 30 lines of `~/job-search/pipeline.log`
- Summarize the error in plain English (likely causes: missing API key in `.env`, `master-resume.md` empty, network timeout)
- Don't dump the stack trace unless the user asks

## First run

If `scripts/.venv` does not exist, run the bootstrap first:
- Windows: `powershell -ExecutionPolicy Bypass -File scripts\bootstrap.ps1`
- macOS/Linux: `bash scripts/bootstrap.sh`

Then invoke the pipeline.

## Mock mode (for demos / testing)

If the user says "dry run" or "test the pipeline," pass `--mock` — it skips HTTP and uses fixture data so they can see the output shape without burning API credits.

## After the pipeline runs

Do NOT auto-invoke `resume-tailor` unless the user asks. Many users will want to scan the list first. Close your response with: "Say 'tailor the top N' when you want me to start on the highest-scoring matches."

## Guardrails

- If stdout from the pipeline contains `APIFY_TOKEN` or any `.env` value, redact it before showing the user. (The scripts shouldn't leak secrets, but be defensive.)
- If the tracker file already has >500 rows, suggest archiving old REJECTED/WITHDRAWN rows before the next run.
- If the log shows any source returned 0 results for a whole day, mention it once — might be an actor breakage.
