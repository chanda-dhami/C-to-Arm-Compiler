Write-Host ""
Write-Host "=== CrossCraft ARM - Setup & Verification ===" -ForegroundColor Cyan

# 1. Check venv
$pythonExe = (Get-Command python).Source
Write-Host ""
Write-Host "[1] Python executable: $pythonExe"
if ($pythonExe -notlike "*\.venv\*") {
    Write-Host "    WARNING: not running inside .venv" -ForegroundColor Yellow
    Write-Host "    Run: .\.venv\Scripts\Activate.ps1" -ForegroundColor Yellow
} else {
    Write-Host "    OK - running inside .venv" -ForegroundColor Green
}

# 2. Install dependencies
Write-Host ""
Write-Host "[2] Installing dependencies from Backend\requirements.txt ..."
pip install -r Backend\requirements.txt --quiet
if ($LASTEXITCODE -eq 0) {
    Write-Host "    OK" -ForegroundColor Green
} else {
    Write-Host "    pip install reported errors" -ForegroundColor Red
}

# 3. Verify imports
Write-Host ""
Write-Host "[3] Verifying Python imports ..."
$imports = @("flask", "flask_cors", "anytree")
foreach ($pkg in $imports) {
    $result = python -c "import $pkg; print('OK')" 2>&1
    if ($result -match "OK") {
        Write-Host "    $pkg  OK" -ForegroundColor Green
    } else {
        Write-Host "    $pkg  MISSING" -ForegroundColor Red
    }
}

# 4. Check directories
Write-Host ""
Write-Host "[4] Checking Backend directory structure ..."
$dirs = @("Backend\input", "Backend\output", "Backend\errors")
foreach ($d in $dirs) {
    if (Test-Path $d) {
        Write-Host "    $d  exists" -ForegroundColor Green
    } else {
        New-Item -ItemType Directory -Path $d | Out-Null
        Write-Host "    $d  created" -ForegroundColor Yellow
    }
}

# 5. Check ir_to_armv8.py
Write-Host ""
Write-Host "[5] Checking for ir_to_armv8.py ..."
if (Test-Path "Backend\modules\ir_to_armv8.py") {
    Write-Host "    Found" -ForegroundColor Green
} else {
    Write-Host "    NOT FOUND - Backend\modules\ir_to_armv8.py is MISSING" -ForegroundColor Red
    Write-Host "    This file must exist for compilation to succeed" -ForegroundColor Yellow
}

# 6. Smoke test
Write-Host ""
Write-Host "[6] Running compiler smoke-test ..."
$testFile = "Backend\input\_smoke_test.c"
$lines = @(
    "void main(void) {",
    "    int x;",
    "    x = 42;",
    "    output(x);",
    "}"
)
$lines | Set-Content $testFile

$result = python Backend\compiler.py $testFile 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "    Smoke test PASSED" -ForegroundColor Green
} else {
    Write-Host "    Smoke test FAILED - compiler output:" -ForegroundColor Red
    Write-Host ($result | Out-String) -ForegroundColor Red
}
Remove-Item $testFile -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "=== Done. Fix any RED items above before starting Flask. ===" -ForegroundColor Cyan
Write-Host "Then run:  python Backend\app.py"
Write-Host ""