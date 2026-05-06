"""
run_pipeline.py — one-shot orchestrator. Scrape → score → digest.

This is what cron / the Cowork scheduled task / the Cowork skill invokes.

Usage:
    python run_pipeline.py                 # full run
    python run_pipeline.py --mock          # no network, fixture data
    python run_pipeline.py --since 24h     # custom freshness window
"""
from __future__ import annotations

import argparse
import io
import json
import logging
import os
import smtplib
import sys
from datetime import date
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / "scripts" / ".env")

# local modules
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import scrape_jobs  # noqa: E402
import score_jobs   # noqa: E402


log = logging.getLogger("pipeline")


def load_config() -> dict[str, Any]:
    with open(REPO_ROOT / "config.yaml") as f:
        return yaml.safe_load(f)


def setup_file_logging(log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    fh = logging.FileHandler(log_path)
    fh.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)-7s %(name)s %(message)s"
    ))
    logging.getLogger().addHandler(fh)


def send_digest(kept: list[dict[str, Any]], cfg: dict[str, Any]) -> None:
    mode = cfg.get("digest_mode", "stdout")
    top_n = cfg.get("digest_top_n", 10)

    # Sort highest-scoring first for the digest
    kept_sorted = sorted(kept, key=lambda j: -j.get("match_score", 0))[:top_n]

    if not kept_sorted:
        body = "No new jobs scored above threshold today."
    else:
        lines = [f"{j['match_score']:>3}  {j['company']:<30}  {j['title']}"
                 f"\n     {j['url']}\n     {j.get('match_reasoning', '')}"
                 for j in kept_sorted]
        body = (f"Job pipeline digest for {date.today().isoformat()}\n"
                f"{len(kept)} new jobs scored above threshold. Top {len(kept_sorted)}:\n\n"
                + "\n\n".join(lines))

    if mode == "stdout" or mode == "none":
        if mode == "stdout":
            print("\n" + "=" * 60)
            print(body)
            print("=" * 60)
        return

    if mode == "gmail":
        user = os.environ.get("GMAIL_ADDRESS")
        pw = os.environ.get("GMAIL_APP_PASSWORD")
        if not (user and pw):
            log.warning("digest_mode=gmail but GMAIL_* env vars missing; skipping")
            return
        msg = MIMEText(body)
        msg["Subject"] = f"Job digest — {date.today().isoformat()}"
        msg["From"] = user
        msg["To"] = user
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
                s.login(user, pw.replace(" ", ""))
                s.send_message(msg)
            log.info("digest emailed to %s", user)
        except smtplib.SMTPException as e:
            log.error("gmail send failed: %s", e)
        return

    log.warning("unknown digest_mode %r", mode)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s %(message)s",
    )

    cfg = load_config()
    log_path = Path(os.path.expanduser(cfg["log_path"])).resolve()
    setup_file_logging(log_path)
    log.info("=== pipeline starting (mock=%s) ===", args.mock)

    # scrape
    scrape_args = ["--mock"] if args.mock else []
    if args.verbose:
        scrape_args.append("--verbose")
    scrape_buf = io.StringIO()
    orig_stdout = sys.stdout
    try:
        sys.stdout = scrape_buf
        scrape_rc = scrape_jobs.main(scrape_args)
    finally:
        sys.stdout = orig_stdout
    if scrape_rc != 0:
        log.error("scrape exited non-zero: %d", scrape_rc)
        return scrape_rc
    new_jobs = json.loads(scrape_buf.getvalue() or "[]")
    log.info("scrape: %d new jobs", len(new_jobs))

    if not new_jobs:
        send_digest([], cfg)
        log.info("=== pipeline done — no new jobs ===")
        return 0

    # score (feed JSON through stdin simulation)
    score_args = ["--mock"] if args.mock else []
    if args.verbose:
        score_args.append("--verbose")
    score_buf = io.StringIO()
    orig_stdin = sys.stdin
    try:
        sys.stdin = io.StringIO(json.dumps(new_jobs))
        sys.stdout = score_buf
        score_rc = score_jobs.main(score_args)
    finally:
        sys.stdin = orig_stdin
        sys.stdout = orig_stdout
    if score_rc != 0:
        log.error("score exited non-zero: %d", score_rc)
        return score_rc
    kept = json.loads(score_buf.getvalue() or "[]")
    log.info("score: %d jobs above threshold", len(kept))

    # digest
    send_digest(kept, cfg)

    log.info("=== pipeline done — %d new, %d kept ===", len(new_jobs), len(kept))
    return 0


if __name__ == "__main__":
    sys.exit(main())
