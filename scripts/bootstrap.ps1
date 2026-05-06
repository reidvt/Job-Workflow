# bootstrap.ps1 -- first-time setup for Windows users.
# Run once from the job-workflow folder:
#   cd C:\path\to\job-workflow
#   powershell -ExecutionPolicy Bypass -File scripts\bootstrap.ps1

$ErrorActionPreference = "Stop"

Write-Host "=== Job workflow bootstrap ===" -ForegroundColor Cyan

# 1. Check prerequisites
function Require-Cmd($name, $hint) {
    if (-not (Get-Command $name -ErrorAction SilentlyContinue)) {
        Write-Host "ERROR: $name not found on PATH." -ForegroundColor Red
        Write-Host "  $hint"
        exit 1
    }
}
Require-Cmd "python" "Install Python 3.11+ from https://www.python.org/downloads/ (check 'Add to PATH')"

# 2. Create ~/job-search folder tree
$jobSearch = Join-Path $env:USERPROFILE "job-search"
$tailored  = Join-Path $jobSearch "tailored"
New-Item -ItemType Directory -Force -Path $jobSearch  | Out-Null
New-Item -ItemType Directory -Force -Path $tailored   | Out-Null
Write-Host "Created $jobSearch" -ForegroundColor Green

# 3. Seed stub files if they don't exist
$stubs = @{
    "master-resume.md"  = "# <Your Name>`n`nPaste or rewrite your master resume here in plain markdown. Include every role, project, CTF, certification, and coursework bullet you might want to use. The resume-tailor skill reorders from this file."
    "achievements.md"   = "# Achievements bank`n`nOptional. A larger pool of bullets the tailor can pick from.`n`n- "
    "target-roles.md"   = "# Target roles`n`n- ML engineer (CV / NLP)`n- Security engineer (SOC / detection)`n- Vulnerability researcher / AppSec`n- AI safety engineer"
    "company-notes.md"  = "# Company notes`n`nRunning research notes per company."
    "preferences.md"    = "# Preferences`n`n- Salary target: `$95K-`$115K`n- Location: open to remote + East Coast`n- Work auth: US citizen`n- Security clearance: eligible"
}
foreach ($name in $stubs.Keys) {
    $path = Join-Path $jobSearch $name
    if (-not (Test-Path $path)) {
        Set-Content -Path $path -Value $stubs[$name] -Encoding UTF8
        Write-Host "  seeded $name" -ForegroundColor DarkGray
    }
}

# 4. Python venv + deps
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvDir   = Join-Path $scriptDir ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
# Recreate venv if it exists but python.exe is missing (interrupted previous run)
if ((Test-Path $venvDir) -and (-not (Test-Path $venvPython))) {
    Write-Host "Incomplete venv detected -- recreating..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force $venvDir
}
if (-not (Test-Path $venvDir)) {
    Write-Host "Creating Python venv..." -ForegroundColor Cyan
    python -m venv $venvDir
}
& $venvPython -m pip install --upgrade pip | Out-Null
& $venvPython -m pip install -r (Join-Path $scriptDir "requirements.txt")
Write-Host "Python deps installed" -ForegroundColor Green

# 5. .env from example if missing
$envFile = Join-Path $scriptDir ".env"
$envExample = Join-Path $scriptDir ".env.example"
if (-not (Test-Path $envFile)) {
    Copy-Item $envExample $envFile
    Write-Host "Created scripts\.env -- EDIT IT NOW with your API keys" -ForegroundColor Yellow
}

# 6. Copy skills into user's skills folder
$cowork = Join-Path $env:USERPROFILE ".claude\skills"
New-Item -ItemType Directory -Force -Path $cowork | Out-Null
$repoSkills = Split-Path -Parent $scriptDir | Join-Path -ChildPath "skills"
Copy-Item -Recurse -Force "$repoSkills\*" $cowork
Write-Host "Copied 5 skills into $cowork" -ForegroundColor Green

Write-Host ""
Write-Host "=== Bootstrap complete ===" -ForegroundColor Cyan
Write-Host "Next steps:"
Write-Host "  1. Edit scripts\.env with your APIFY_TOKEN, RAPIDAPI_KEY, ANTHROPIC_API_KEY"
Write-Host "  2. Replace the placeholder in ~/job-search/master-resume.md"
Write-Host "  3. Test with mock data:"
Write-Host "       scripts\.venv\Scripts\python scripts\run_pipeline.py --mock"
Write-Host "  4. Real run:"
Write-Host "       scripts\.venv\Scripts\python scripts\run_pipeline.py"
Write-Host "  5. See QUICKSTART.md to schedule it"
