"""
scrape_jobs.py — pull raw job listings from enabled sources, normalize, dedupe.

Outputs a JSON list of new jobs on stdout AND appends their IDs to the state file.

Usage:
    python scrape_jobs.py                # uses ../config.yaml
    python scrape_jobs.py --dry-run      # hit APIs but don't update state
    python scrape_jobs.py --mock         # no network; returns fixture data
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any

import requests
import yaml
from dotenv import load_dotenv


REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / "scripts" / ".env")

log = logging.getLogger("scrape")


def expand(path: str) -> Path:
    return Path(os.path.expanduser(path)).resolve()


def load_config() -> dict[str, Any]:
    with open(REPO_ROOT / "config.yaml") as f:
        return yaml.safe_load(f)


def load_state(path: Path) -> set[str]:
    if not path.exists():
        return set()
    try:
        return set(json.loads(path.read_text()))
    except (json.JSONDecodeError, OSError):
        log.warning("state file unreadable, starting fresh: %s", path)
        return set()


def save_state(path: Path, seen: set[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(seen)))


def job_id(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()[:16]


# ---------------------------------------------------------------- sources ---


def scrape_linkedin_apify(query: str, location: str, actor: str, max_items: int,
                          token: str) -> list[dict[str, Any]]:
    """Run the Apify LinkedIn-jobs-scraper actor via async run + poll.

    Uses start → poll → fetch pattern instead of run-sync, which is compatible
    with the Apify free plan. Actor hits LinkedIn's public guest endpoint.
    """
    actor_id = actor.replace("/", "~")
    base = "https://api.apify.com/v2"

    body = {
        "count": max_items,
        "scrapeCompany": False,
        "urls": [
            "https://www.linkedin.com/jobs/search/"
            f"?keywords={requests.utils.quote(query)}"
            f"&location={requests.utils.quote(location)}"
            "&f_TPR=r259200"  # posted in last 72h
        ],
    }

    # 1. Start async run
    run_resp = requests.post(
        f"{base}/acts/{actor_id}/runs?token={token}",
        json=body, timeout=30,
    )
    run_resp.raise_for_status()
    run = run_resp.json()["data"]
    run_id = run["id"]
    dataset_id = run["defaultDatasetId"]

    # 2. Poll until terminal status (max ~3 min)
    for _ in range(36):
        time.sleep(5)
        status_resp = requests.get(
            f"{base}/actor-runs/{run_id}?token={token}", timeout=15
        )
        status_resp.raise_for_status()
        status = status_resp.json()["data"]["status"]
        if status == "SUCCEEDED":
            break
        if status in ("FAILED", "ABORTED", "TIMED-OUT"):
            raise RuntimeError(f"Apify run {run_id} ended with status {status}")

    # 3. Fetch dataset items
    items_resp = requests.get(
        f"{base}/datasets/{dataset_id}/items?token={token}&limit={max_items}",
        timeout=30,
    )
    items_resp.raise_for_status()
    items = items_resp.json()

    out = []
    for d in items:
        link = d.get("link") or d.get("jobUrl") or d.get("url")
        if not link:
            continue
        out.append({
            "job_id": job_id(link),
            "source": "linkedin",
            "url": link,
            "title": d.get("title") or "",
            "company": d.get("companyName") or d.get("company") or "",
            "location": d.get("location") or "",
            "posted": d.get("postedAt") or d.get("postedTime") or "",
            "description": (d.get("description") or d.get("descriptionText") or "")[:8000],
        })
    return out


def scrape_jsearch(query: str, location: str, endpoint: str, max_items: int,
                   key: str) -> list[dict[str, Any]]:
    """Query RapidAPI JSearch for Indeed + other aggregated sources."""
    params = {
        "query": f"{query} in {location}",
        "page": "1",
        "num_pages": "1",
        "date_posted": "3days",
    }
    headers = {
        "X-RapidAPI-Key": key,
        "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
    }
    resp = requests.get(endpoint, headers=headers, params=params, timeout=60)
    resp.raise_for_status()
    data = resp.json().get("data", [])[:max_items]
    out = []
    for d in data:
        link = d.get("job_apply_link") or d.get("job_google_link")
        if not link:
            continue
        out.append({
            "job_id": d.get("job_id") or job_id(link),
            "source": d.get("job_publisher", "jsearch").lower(),
            "url": link,
            "title": d.get("job_title") or "",
            "company": d.get("employer_name") or "",
            "location": ", ".join(filter(None, [
                d.get("job_city"), d.get("job_state"), d.get("job_country"),
            ])),
            "posted": d.get("job_posted_at_datetime_utc") or "",
            "description": (d.get("job_description") or "")[:8000],
        })
    return out


# --------------------------------------------------------------- fixtures ---


def mock_jobs() -> list[dict[str, Any]]:
    return [
        {
            "job_id": "mock0001",
            "source": "linkedin",
            "url": "https://example.com/jobs/mock0001",
            "title": "SOC Analyst — New Grad",
            "company": "ExampleCorp",
            "location": "Remote, US",
            "posted": "2026-04-20",
            "description": (
                "Entry-level SOC analyst role. Required: familiarity with "
                "SIEM tools, Python scripting, basic detection engineering. "
                "Preferred: CTF experience, Security+ cert, threat intel."
            ),
        },
        {
            "job_id": "mock0002",
            "source": "jsearch",
            "url": "https://example.com/jobs/mock0002",
            "title": "Senior Principal Security Architect",
            "company": "MegaBank",
            "location": "NYC",
            "posted": "2026-04-20",
            "description": (
                "15+ years security architecture experience required. "
                "CISSP mandatory. Will lead a team of 40 engineers."
            ),
        },
    ]


# --------------------------------------------------------------- pipeline ---


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                        help="don't persist to state file")
    parser.add_argument("--mock", action="store_true",
                        help="skip HTTP calls, return fixture data")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s %(message)s",
    )

    cfg = load_config()
    state_path = expand(cfg["state_path"])
    seen = load_state(state_path)
    log.info("loaded %d previously-seen job ids from %s", len(seen), state_path)

    new_jobs: list[dict[str, Any]] = []

    if args.mock:
        new_jobs = [j for j in mock_jobs() if j["job_id"] not in seen]
    else:
        apify_token = os.environ.get("APIFY_TOKEN")
        rapid_key = os.environ.get("RAPIDAPI_KEY")

        for query in cfg["queries"]:
            for location in cfg["locations"]:
                log.info("querying: %r in %r", query, location)

                if cfg["sources"]["linkedin"]["enabled"] and apify_token:
                    try:
                        items = scrape_linkedin_apify(
                            query, location,
                            cfg["sources"]["linkedin"]["actor"],
                            cfg["sources"]["linkedin"]["max_per_query"],
                            apify_token,
                        )
                        log.info("  linkedin: %d items", len(items))
                        new_jobs.extend(j for j in items if j["job_id"] not in seen)
                    except requests.HTTPError as e:
                        log.error("  linkedin failed: %s", e)

                if cfg["sources"]["jsearch"]["enabled"] and rapid_key:
                    try:
                        items = scrape_jsearch(
                            query, location,
                            cfg["sources"]["jsearch"]["endpoint"],
                            cfg["sources"]["jsearch"]["max_per_query"],
                            rapid_key,
                        )
                        log.info("  jsearch:  %d items", len(items))
                        new_jobs.extend(j for j in items if j["job_id"] not in seen)
                    except requests.HTTPError as e:
                        log.error("  jsearch failed: %s", e)

                # gentle pacing
                time.sleep(1.0)

    # deduplicate within this run too (same URL across sources)
    by_id: dict[str, dict[str, Any]] = {}
    for j in new_jobs:
        by_id.setdefault(j["job_id"], j)
    new_jobs = list(by_id.values())

    log.info("total new jobs this run: %d", len(new_jobs))

    if not args.dry_run:
        seen.update(j["job_id"] for j in new_jobs)
        save_state(state_path, seen)

    json.dump(new_jobs, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
