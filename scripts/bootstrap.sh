#!/usr/bin/env bash
# bootstrap.sh — first-time setup for macOS / Linux users.
# Run once from the job-workflow folder:
#   cd /path/to/job-workflow
#   bash scripts/bootstrap.sh

set -euo pipefail

printf '\033[36m=== Job workflow bootstrap ===\033[0m\n'

require() {
  command -v "$1" >/dev/null 2>&1 || { echo "ERROR: $1 not on PATH. $2" >&2; exit 1; }
}
require python3 "Install Python 3.11+"

JOB_SEARCH="$HOME/job-search"
mkdir -p "$JOB_SEARCH/tailored"
echo "Created $JOB_SEARCH"

seed() {
  local path="$1" content="$2"
  [ -f "$path" ] || { printf '%s\n' "$content" > "$path"; echo "  seeded $(basename "$path")"; }
}
seed "$JOB_SEARCH/master-resume.md" "# <Your Name>

Paste or rewrite your master resume here in plain markdown. Include every role, project, CTF, certification, and coursework bullet you might want to use. The resume-tailor skill reorders from this file."
seed "$JOB_SEARCH/achievements.md"  "# Achievements bank

Optional. A larger pool of bullets the tailor can pick from.

- "
seed "$JOB_SEARCH/target-roles.md"  "# Target roles

- ML engineer (CV / NLP)
- Security engineer (SOC / detection)
- Vulnerability researcher / AppSec
- AI safety engineer"
seed "$JOB_SEARCH/company-notes.md" "# Company notes

Running research notes per company."
seed "$JOB_SEARCH/preferences.md"   "# Preferences

- Salary target: \$95K-\$115K
- Location: open to remote + East Coast
- Work auth: US citizen
- Security clearance: eligible"

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
VENV="$SCRIPT_DIR/.venv"
[ -d "$VENV" ] || { echo "Creating Python venv..."; python3 -m venv "$VENV"; }
"$VENV/bin/pip" install --upgrade pip --quiet
"$VENV/bin/pip" install -r "$SCRIPT_DIR/requirements.txt"
echo "Python deps installed"

[ -f "$SCRIPT_DIR/.env" ] || { cp "$SCRIPT_DIR/.env.example" "$SCRIPT_DIR/.env"; \
  printf '\033[33mCreated scripts/.env — EDIT with your API keys\033[0m\n'; }

COWORK="$HOME/.claude/skills"
mkdir -p "$COWORK"
cp -R "$SCRIPT_DIR/../skills/." "$COWORK/"
echo "Copied 5 skills into $COWORK"

cat <<EOF

=== Bootstrap complete ===
Next steps:
  1. Edit scripts/.env with your APIFY_TOKEN, RAPIDAPI_KEY, ANTHROPIC_API_KEY
  2. Replace the placeholder in ~/job-search/master-resume.md
  3. Mock test: scripts/.venv/bin/python scripts/run_pipeline.py --mock
  4. Real run: scripts/.venv/bin/python scripts/run_pipeline.py
  5. See QUICKSTART.md to schedule it
EOF
