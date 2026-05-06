---
name: outreach-drafter
description: Find recruiters or relevant engineers at a target company via Apollo.io MCP, verify emails via Hunter, and draft personalized LinkedIn connect notes plus follow-up emails. Always leaves outreach as Gmail drafts — never auto-sends. Use when the user says "find contacts at X," "draft outreach for this job," or "get me a referral path into X."
---

# Outreach Drafter

## When this skill runs

After `resume-tailor`, or when the user asks for contacts at a company.

## Required inputs

- **Company name** (and domain if you can infer it)
- **Role title** being applied to
- **The tailored resume folder** (so you can reference specifics in the message)
- Optional: user's LinkedIn URL, GitHub URL, portfolio

## Process

### Step 1 — Find contacts via Apollo MCP

Use the Apollo MCP tool to search for people at the target company. Prioritize, in order:

1. **Technical recruiters** for the exact role family (search titles: "technical recruiter," "university recruiter," "campus recruiter," "early career recruiter")
2. **Hiring manager candidates** — search titles that would manage this role (e.g., "Security Engineering Manager" for a SOC role; "ML Engineering Lead" for an MLE role)
3. **Peer engineers** — IC's in the same team, ideally ones with LinkedIn activity suggesting they post about hiring

Return 3–5 contacts. For each capture: name, title, LinkedIn URL, email (if Apollo has it), location.

Apollo free tier = 100 credits/mo, so be efficient. One search-with-filters call per company, not per role-family.

### Step 2 — Verify emails via Hunter

For any email Apollo returns, run it through Hunter's email-verifier to check deliverability. Flag any that come back "risky" or "undeliverable" — don't use those. For deliverable ones, note the confidence score in your report.

If Apollo didn't return an email for someone you want to reach, try Hunter's domain + name search as a fallback.

### Step 3 — Draft messages

Produce three artifacts per contact:

**A. LinkedIn connection note (≤ 300 characters, LinkedIn's limit)**

Formula:
- Line 1: Specific hook — a recent post, shared school/CTF/project, a product the company ships you've actually used
- Line 2: One-sentence reason you're reaching out (applied to X role, would value 10 min to ask about Y)
- NO "I hope this finds you well." NO "I came across your profile."

**B. Follow-up email (send 2–3 days after connection accepts, or as the first touch if you have their email and no LinkedIn match)**

Four short paragraphs:
1. Context: how you found them + what you want
2. Why you + this role specifically (name one thing from your tailored resume)
3. The ask (15-min chat? Resume review? Referral?) — be concrete, one ask
4. Make it easy to say no ("totally understand if timing isn't right") + signature with links

Length: under 150 words. Mobile-readable.

**C. Referral-request variant** — same structure, but the ask is explicitly "would you feel comfortable referring me internally if you think my background fits?"

### Step 4 — Save + queue

For each contact, save to `~/job-search/tailored/<Company>-<Role>/outreach/<contact-lastname>.md`:

```markdown
# <Name> — <Title>
- LinkedIn: <url>
- Email: <email> (verified: <score>)
- Notes: <anything from their profile worth remembering>

## LinkedIn connect note
<text>

## Follow-up email
Subject: <subject>

<body>

## Status
DRAFT — not sent
```

Then call the Gmail MCP to **create drafts** (not send) for the email versions. Use a clear subject pattern like `Intro — <User's Name>, <role> candidate`.

### Step 5 — Report back

Output:
- How many contacts found, with names and titles
- Which emails verified clean vs. risky
- Drafts created in Gmail (count + quick preview of one)
- Reminder: **review and send manually.** Never tell the user you "sent" anything.
- Quick suggestion: if no recruiter was found, suggest connecting with 1–2 peer engineers instead and say why

## Rules

- **Never auto-send.** Only create drafts.
- **No templates.** If two contacts at the same company get identical messages, they will compare notes. Each message must reference something specific to that person (post, project, bio detail, alma mater).
- **Stay under LinkedIn's daily connect ceiling.** If the user already sent ≥ 15 connects today (check the tracker), advise them to queue the LinkedIn ones for tomorrow.
- **Tone: peer-to-peer, not fan.** "I'd love to learn how your team approaches X" not "I deeply admire your work."
- **If Apollo returns nothing useful,** tell the user honestly. Suggest checking LinkedIn People search manually or trying the company's "Team" page.

## CAN-SPAM note

Every email must include the user's real name + an easy way to not hear from them again ("happy to stop reaching out if this isn't the right path — just let me know"). Not a legal unsubscribe link, but the spirit of CAN-SPAM applies to individual cold outreach.

## Example session

User: `outreach-drafter for the Anthropic Security Engineer role`

You:
1. Apollo MCP → search `{company: "Anthropic", titles: ["recruiter", "security", "technical recruiter"]}` → 4 contacts
2. Hunter verifier on all 4 → 3 clean, 1 risky
3. Draft 3 LinkedIn notes + 3 emails referencing specific Anthropic papers or products the user's resume already shows interest in
4. Save to outreach folder; create 3 Gmail drafts
5. Report:

   > Found 4 contacts: Maya Chen (University Recruiter, verified email), Jordan Park (Security Engineering Manager, verified), Alex Rivera (Security Engineer IC, verified), David Wu (Recruiter, email risky — LinkedIn only). Drafts sitting in Gmail under "Intro — Rei, Security Engineer candidate." LinkedIn notes ready to paste. Review before sending — I flagged one line in Jordan's email where I wasn't sure about the CTF team name.
