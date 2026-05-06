"""
score_jobs.py — score jobs vs. master resume using the Anthropic API.

Reads new jobs on stdin (or from --input file). Calls Claude Haiku on each
with the master resume in the system prompt. Appends jobs scoring >= min_score
to the tracker CSV. Prints the kept rows on stdout as JSON.

Usage (pipelined, typical):
    python scrape_jobs.py | python score_jobs.py

Standalone:
    python score_jobs.py --input new_jobs.json --mock
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

import yaml
from anthropic import Anthropic
from dotenv import load_dotenv


REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / "scripts" / ".env")

log = logging.getLogger("score")


TRACKER_COLUMNS = [
    "job_id", "date_added", "date_applied", "company", "role", "location",
    "url", "source", "match_score", "match_reasoning", "status",
    "last_action", "contacts", "outreach_status", "next_action", "notes",
]


SYSTEM_PROMPT = """You score how well a single job fits a resume.

Return STRICT JSON with no preamble and no markdown fencing. Schema:
  {"score": <int 0-100>, "reasoning": "<one sentence, <= 30 words>"}

Scoring rubric:
  90-100: dream fit, apply today, user exceeds most requirements
  75-89:  strong fit, clear evidence in resume for most must-haves
  60-74:  stretch, a couple of gaps but worth a tailored app
  40-59:  weak, apply only if a referral exists
  0-39:   wrong role family or seniority mismatch

Penalize seniority mismatch aggressively — a new-grad applying to a Senior
Principal role should score <20 regardless of skill overlap."""


def expand(path: str) -> Path:
    return Path(os.path.expanduser(path)).resolve()


def load_config() -> dict[str, Any]:
    with open(REPO_ROOT / "config.yaml") as f:
        return yaml.safe_load(f)


def load_resume(path: Path) -> str:
    if not path.exists():
        log.error("master resume not found at %s — create it first", path)
        sys.exit(2)
    return path.read_text(encoding="utf-8")


def ensure_tracker(path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        csv.writer(f).writerow(TRACKER_COLUMNS)
    log.info("created tracker at %s", path)


def already_in_tracker(path: Path, job_id: str) -> bool:
    if not path.exists():
        return False
    with open(path, newline="") as f:
        return any(row.get("job_id") == job_id for row in csv.DictReader(f))


def append_row(path: Path, row: dict[str, Any]) -> None:
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TRACKER_COLUMNS)
        # fill missing keys with empty string
        w.writerow({c: row.get(c, "") for c in TRACKER_COLUMNS})


def score_one(client: Anthropic, model: str, resume: str,
              job: dict[str, Any]) -> tuple[int, str]:
    user_msg = (
        f"RESUME:\n{resume}\n\n"
        f"JOB:\n"
        f"Title: {job['title']}\n"
        f"Company: {job['company']}\n"
        f"Location: {job['location']}\n"
        f"Description:\n{job['description'][:6000]}"
    )
    resp = client.messages.create(
        model=model,
        max_tokens=200,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    return parse_score(text)


def parse_score(text: str) -> tuple[int, str]:
    """Lenient JSON extraction — the model occasionally wraps in fences."""
    m = re.search(r"\{.*?\}", text, re.DOTALL)
    if not m:
        log.warning("no JSON in response: %r", text[:200])
        return 0, "parse-error"
    try:
        obj = json.loads(m.group(0))
        score = int(obj.get("score", 0))
        reasoning = str(obj.get("reasoning", "")).strip()
        return max(0, min(100, score)), reasoning
    except (ValueError, TypeError) as e:
        log.warning("bad JSON: %s — %r", e, m.group(0))
        return 0, "parse-error"


def mock_score(job: dict[str, Any]) -> tuple[int, str]:
    """Used with --mock: no API call, just plausible output."""
    title = job["title"].lower()
    if any(k in title for k in ("principal", "staff", "senior", "director")):
        return 18, "seniority mismatch — role requires years beyond new-grad"
    if any(k in title for k in ("soc", "detection", "ml engineer", "security")):
        return 82, "strong keyword overlap with resume; entry-level appropriate"
    return 55, "loose fit — would require significant tailoring"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path,
                        help="read jobs JSON from file instead of stdin")
    parser.add_argument("--mock", action="store_true",
                        help="skip API calls, use heuristic scoring")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s %(message)s",
    )

    cfg = load_config()
    resume_path = expand(cfg["master_resume_path"])
    tracker_path = expand(cfg["tracker_path"])
    ensure_tracker(tracker_path)

    resume = "" if args.mock else load_resume(resume_path)

    # ingest
    raw = args.input.read_text() if args.input else sys.stdin.read()
    try:
        jobs = json.loads(raw) if raw.strip() else []
    except json.JSONDecodeError as e:
        log.error("stdin was not valid JSON: %s", e)
        return 2

    if not jobs:
        log.info("no jobs to score")
        sys.stdout.write("[]\n")
        return 0

    client = None if args.mock else Anthropic()
    model = cfg["scoring_model"]
    min_score = cfg["min_score"]

    kept: list[dict[str, Any]] = []
    for j in jobs:
        if already_in_tracker(tracker_path, j["job_id"]):
            log.debug("skip already-tracked %s", j["job_id"])
            continue

        if args.mock:
            score, reasoning = mock_score(j)
        else:
            try:
                score, reasoning = score_one(client, model, resume, j)
            except Exception as e:
                log.error("scoring failed for %s: %s", j["job_id"], e)
                continue

        log.info("score %3d  %-40s  %s", score, j["company"][:40], j["title"][:40])

        if score < min_score:
            continue

        row = {
            "job_id": j["job_id"],
            "date_added": date.today().isoformat(),
            "company": j["company"],
            "role": j["title"],
            "location": j["location"],
            "url": j["url"],
            "source": j["source"],
            "match_score": score,
            "match_reasoning": reasoning,
            "status": "NEW",
            "last_action": date.today().isoformat(),
            "outreach_status": "NONE",
        }
        append_row(tracker_path, row)
        kept.append({**j, "match_score": score, "match_reasoning": reasoning})

    log.info("kept %d / %d jobs (min_score=%d)", len(kept), len(jobs), min_score)
    json.dump(kept, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
