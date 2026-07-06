# Daily-driver launcher for the cc40528-rebased worktree (claude-cli provider).
# Usage from anywhere (or via the `hermes-cc` profile function):
#   hermes-cc chat            # interactive TUI
#   hermes-cc dashboard       # browser GUI
#   hermes-cc gui             # Electron desktop GUI (first run builds it)
#   hermes-cc -z "prompt"     # one-shot
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $root "venv\Scripts\python.exe"   # junction -> live venv
# The dashboard chat pane's Node UI spawns the tui_gateway with bare `python`
# unless HERMES_PYTHON points it at a real interpreter.
$env:HERMES_PYTHON = $venvPython
# Pin the Electron desktop app's backend to THIS worktree (its resolver
# honors the override explicitly for dev checkouts).
$env:HERMES_DESKTOP_HERMES_ROOT = $root
Set-Location $root
& $venvPython (Join-Path $root "hermes_cc.py") @args
