---
name: application-prep
description: Pre-generate answers to the essay and screener questions job applications ask beyond the resume upload. Produces a cheatsheet the user can copy-paste or give to Claude in Chrome to autofill. Use when the user asks "help me fill out this application," "draft my answers for X," or when moving from TAILORED → APPLIED in the tracker.
---

# Application Prep

## Purpose

Most ATS forms ask 3–8 custom questions beyond your resume. This skill drafts defensible, specific answers you can review and paste. Simplify.jobs handles the boilerplate fields; this handles the text boxes.

## Required inputs

- The tailored resume folder (so answers stay consistent with what you're submitting)
- The job description (for role-specific grounding)
- The application URL or a paste of the questions
- Optional: company research notes (from `company-notes.md`)

## Process

### Step 1 — Extract the questions

If given a URL, use WebFetch or (better) Claude in Chrome to read the form. If the user pastes questions, parse them.

Classify each question into one of:

1. **Why us** — "Why do you want to work at X?"
2. **Why this role** — "Why are you interested in this position?"
3. **Behavioral** — "Tell us about a time you..." (STAR format territory)
4. **Technical screener** — "Explain how you'd detect lateral movement" / "Design a simple ML training pipeline"
5. **Logistics** — visa status, salary expectation, start date, relocation, clearance
6. **EEOC / demographic** — self-ID questions; draft "prefer not to say" unless user has a stated preference
7. **Portfolio prompts** — links, GitHub, projects

### Step 2 — Draft answers

General rules:

- **Length discipline.** Short text box → 2–3 sentences. Paragraph box → 80–120 words. Essay → 200–300 words max. Never fill to the character limit just because you can.
- **Name one concrete thing per answer.** A specific product line, a specific research paper, a specific internal tool. Vague enthusiasm reads as AI-generated.
- **Ground in the user's real resume.** Never fabricate experience. If the question requires experience the user doesn't have, write the answer in the conditional ("In my detection-engineering project at Fairfield, I..." not "At my SOC job, I...").
- **Salary: one range, informed.** Default to levels.fyi or Glassdoor median for new-grad at that company ± 10%. If the user has provided a number in `~/job-search/preferences.md`, use that instead.
- **Behavioral: STAR, tight.** Situation (1 line), Task (1 line), Action (2–3 lines, the meat), Result (1 line with a number if possible).
- **Technical screeners: don't outsmart yourself.** If the JD is for entry-level, give the entry-level correct answer. Don't reach for novel architectures that will get follow-up questions the user can't answer in an interview.

### Step 3 — Produce the cheatsheet

Save `~/job-search/tailored/<Company>-<Role>/application-answers.md`:

```markdown
# <Company> — <Role> application cheatsheet

## Logistics
- Work authorization: <value>
- Require sponsorship: <yes/no>
- Salary expectation: <range + brief rationale>
- Earliest start: <date>
- Willing to relocate: <value>

## Why us (<N> chars)
<answer>

## Why this role (<N> chars)
<answer>

## Behavioral — <question paraphrase>
<answer in STAR>

## Technical screener — <question paraphrase>
<answer>

## Portfolio links
- GitHub: <url>
- Website: <url>
- Top 3 projects to mention: <list>

## EEOC / Demographics
Drafted as "Prefer not to say" — change if you want to self-ID.
```

### Step 4 — Hand off for autofill

Output to the user:
- Path to the cheatsheet
- Suggestion: open the application tab, activate Simplify Copilot for standard fields, then switch to Claude in Chrome and say "paste each section of `application-answers.md` into the matching form field."
- Remind them: **read each answer before submit.** Claude in Chrome fills fast; a typo gets noticed.

### Step 5 — Update tracker

Ask: "Did you submit? If yes, update tracker to APPLIED?"

## Anti-patterns

- **Never answer "Why us" with company boilerplate.** "Your commitment to innovation" = instant reject. Pick a specific product/research/value/policy and say why it matters to you personally.
- **Never use the same behavioral story twice for the same company.** If the user is applying to a second role there, ask which story they used last time.
- **Don't inflate salary just because Claude thinks it's a strong match.** Overshooting by 30%+ is how people get auto-filtered.

## Example session

User: `application-prep for the Snowflake Detection Engineer posting`

You:
1. Pull the tailored folder and JD
2. Extract 6 questions from the Workday form (WebFetch the page)
3. Categorize: 1 why-us, 1 why-role, 2 behavioral, 1 technical, 1 salary
4. Draft each, save cheatsheet
5. Report:

   > Cheatsheet ready at `tailored/Snowflake-DetectionEngineer/application-answers.md`. 6 answers drafted. Flags: salary expectation ($95K–$110K) is ~15% below current levels.fyi new-grad data; adjust up if you want. Technical screener assumes you recognize "Sigma rules" — you do, it's in your master resume.
