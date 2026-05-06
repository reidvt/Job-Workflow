---
name: resume-tailor
description: Tailor a master resume to a specific job description for ATS keyword matching without sacrificing authenticity. Produces a final .docx + one-page cover letter and a diff summary for human review. Use when the user pastes a job description, provides a job URL, or asks to "tailor my resume for X role."
---

# Resume Tailor

## When this skill runs

The user will give you one of:
- A pasted job description
- A URL to a posting (use WebFetch to pull the JD)
- A row reference like "tailor for row 7 in the tracker"

## Inputs Claude should gather

Before tailoring, confirm you have:

1. **The job description** — full text
2. **Master resume** — default path `~/job-search/master-resume.md`. If missing, ask the user to paste or point to it.
3. **Achievements bank** — default `~/job-search/achievements.md`. Optional but improves output.
4. **Target role taxonomy** — default `~/job-search/target-roles.md`. Helps you recognize role family.

If any are missing, ask once, then proceed with what you have.

## Process

### Step 1 — Parse the JD

Extract, in your head (do not output this as a wall of text):
- Hard requirements vs. preferred qualifications
- Top 10 ATS keywords (tools, frameworks, certifications, methodologies)
- Role family (SOC/security engineering/ML engineering/research/SRE/etc.)
- Seniority signals (years, "new grad," "entry level")
- Company context that affects tone (FAANG vs. startup vs. gov contractor)

### Step 2 — Score the match

Produce a 1–2 sentence honest assessment:
- What the user clearly has
- What's missing or weak
- Whether this is worth applying to (under-qualified by 1 bucket = yes; by 2 = only if there's a referral)

### Step 3 — Tailor

Rules of tailoring, in priority order:

1. **Never invent.** If the JD asks for Kubernetes and the user doesn't have it, don't add it. Surface the gap in the diff summary instead.
2. **Reorder before rewrite.** Move the most-relevant experience bullets to the top of each role. Demote irrelevant ones.
3. **Mirror terminology.** If the JD says "threat detection" and the master says "anomaly detection," change to "threat detection" *if* the underlying work genuinely fits. If it doesn't, leave it.
4. **Swap bullets from the achievements bank.** If a role has 5 bullets and only 2 are relevant, pull 2–3 better-fitting bullets from `achievements.md`.
5. **Rewrite the summary/objective** (if present) to point at this exact role.
6. **Adjust the skills section** to lead with what the JD asks for. Keep everything the user actually has; just reorder.
7. **Cap at one page for entry-level** unless the master is already two and defensibly full.
8. **Preserve quantified outcomes.** If a bullet has "reduced alert volume 40%," don't edit that number.

### Step 4 — Produce the outputs

Create a subfolder `~/job-search/tailored/<Company>-<RoleShortName>/` containing:

1. `resume.md` — the tailored markdown resume
2. `resume.docx` — convert via the `docx` skill. Font: Calibri 11 or EB Garamond 11. No colors, no graphics. Sections: Name + contact → Summary (2–3 lines, optional) → Skills → Experience → Projects → Education. This layout parses cleanly in Workday/Greenhouse/Lever ATS parsers.
3. `cover-letter.md` — one page, three paragraphs:
   - Opening: why *this* role at *this* company (one concrete reason)
   - Middle: the 2–3 most relevant experiences/projects with outcomes
   - Close: polite ask for consideration and mention of portfolio/GitHub
4. `jd.md` — the original JD, saved for future reference
5. `diff-summary.md` — what you changed vs. master and why

### Step 5 — Report

Output to the user:
- Match score (0–100) with one-line reasoning
- Top 3 ATS keywords you aligned on
- Any gaps the user should know about
- Path to the folder so they can review
- Nudge: "review `diff-summary.md` before sending — I flag anything I'm unsure about"

## Anti-patterns to avoid

- **Keyword stuffing.** If the JD mentions "Kubernetes" 8 times, your tailored resume should not. Once is enough.
- **Tone mimicry.** Don't adopt corporate-speak if the user writes plainly. Authenticity wins at the human review stage.
- **Inflating scope.** "Led a team of 5" when it was a class project of 5 people = cover letter fodder, not resume claim.
- **Over-tailoring.** If you're rewriting >50% of bullets, the user is probably targeting the wrong roles. Say so.

## Example session

User: `use resume-tailor for https://jobs.lever.co/anthropic/abc123`

You:
1. WebFetch the URL, extract JD
2. Read `~/job-search/master-resume.md` and `achievements.md`
3. Score match (say 78/100)
4. Produce the four files in `tailored/Anthropic-SecurityEngineer/`
5. Report in chat:

   > Match 78/100 — strong on Python security tooling and detection engineering from your Snowflake internship; gap on production incident response experience. Aligned keywords: *detection engineering, SIEM, threat modeling*. Flagged one bullet I softened because I wasn't sure the CTF placement was top-10 — check `diff-summary.md`. Files at `~/job-search/tailored/Anthropic-SecurityEngineer/`.
