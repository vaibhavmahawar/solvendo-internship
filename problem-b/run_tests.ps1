$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw "Repository-local Python not found: $python" }
& $python (Join-Path $repo 'test_runner.py')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python (Join-Path $repo 'check_format.py') (Join-Path $repo 'answers.json') (Join-Path $repo 'claims.json')
exit $LASTEXITCODE
