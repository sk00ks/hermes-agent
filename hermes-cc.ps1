# Daily-driver launcher for the cc40528-rebased worktree (claude-cli provider).
# Usage from anywhere:
#   & "$env:LOCALAPPDATA\hermes\hermes-agent-cc40528\hermes-cc.ps1" -p acp-test chat
#   & "$env:LOCALAPPDATA\hermes\hermes-agent-cc40528\hermes-cc.ps1" -p acp-test dashboard
#   & "$env:LOCALAPPDATA\hermes\hermes-agent-cc40528\hermes-cc.ps1" -p acp-test -z "prompt"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $env:LOCALAPPDATA "hermes\hermes-agent\venv\Scripts\python.exe"
# The dashboard chat pane's Node UI spawns the tui_gateway with bare `python`
# unless HERMES_PYTHON points it at a real interpreter (worktree has no venv).
$env:HERMES_PYTHON = $venvPython
Set-Location $root
& $venvPython (Join-Path $root "hermes_cc.py") @args
